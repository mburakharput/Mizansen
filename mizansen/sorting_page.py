"""Integrated review, apply and undo UI for archive filing."""
import copy
import csv
import json
import threading
from collections import Counter
from pathlib import Path, PurePosixPath
from PySide6.QtCore import Qt, QThread, Signal, QAbstractTableModel, QModelIndex, QSortFilterProxyModel
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QTableView, QAbstractItemView, QHeaderView,
    QMessageBox, QLineEdit, QFileDialog, QSplitter, QTreeWidget, QTreeWidgetItem)
from . import sorting_engine as engine


class PlanModel(QAbstractTableModel):
    titles=['Taşı','Fotoğraf','Arşiv / mevcut klasör','Tarih','Durum','Karar gerekçesi','Hedef']
    def __init__(self,page):
        super().__init__(page)
        self.page=page
        self.rows=[]
    def replace(self,rows):
        self.beginResetModel()
        self.rows=rows
        self.endResetModel()
    def rowCount(self,parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)
    def columnCount(self,parent=QModelIndex()):
        return 0 if parent.isValid() else 7
    def headerData(self,section,orientation,role=Qt.ItemDataRole.DisplayRole):
        if role==Qt.ItemDataRole.DisplayRole:
            return self.titles[section] if orientation==Qt.Orientation.Horizontal else section+1
    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row=self.rows[index.row()]
        col=index.column()
        if col==0 and role==Qt.ItemDataRole.CheckStateRole:
            return Qt.CheckState.Checked if row['selected'] else Qt.CheckState.Unchecked
        if role in (Qt.ItemDataRole.DisplayRole,Qt.ItemDataRole.ToolTipRole):
            return ['',row['name'],row['archive_name']+' / '+row['folder'],row['chosen_date'] or 'Bilinmiyor',row['status'],row['reason'],row['target']][col]
    def flags(self,index):
        flags=Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable
        if index.isValid() and index.column()==0:
            row=self.rows[index.row()]
            if row['status'] in ('Hazır','Öneri') and not row.get('already'):
                flags|=Qt.ItemFlag.ItemIsUserCheckable
        return flags
    def setData(self,index,value,role=Qt.ItemDataRole.EditRole):
        if index.isValid() and index.column()==0 and role==Qt.ItemDataRole.CheckStateRole:
            row=self.rows[index.row()]
            if row['status'] not in ('Hazır','Öneri') or row.get('already'):
                return False
            row['selected']=value in (Qt.CheckState.Checked,Qt.CheckState.Checked.value)
            self.dataChanged.emit(index,index,[Qt.ItemDataRole.CheckStateRole])
            self.page.update_summary()
            return True
        return False


class Job(QThread):
    ready=Signal(object)
    failed=Signal(str)
    progress=Signal(str)
    def __init__(self,action,parent):
        super().__init__(parent)
        self.action=action
        self.cancel=threading.Event()
    def run(self):
        try:
            self.ready.emit(self.action(self.cancel,self.progress.emit))
        except Exception as exc:
            self.failed.emit(str(exc))


class SortingPage(QWidget):
    def __init__(self,owner):
        super().__init__(owner)
        self.owner=owner
        self.plan=None
        self.worker=None
        self.last_journal=None
        self.updating=False
        self.closing=False
        layout=QVBoxLayout(self)
        title=QLabel('Fotoğrafları otomatik klasörle')
        title.setObjectName('SectionHeading')
        layout.addWidget(title)
        description=QLabel('Asıl fotoğraflar seçtiğiniz kaynak klasörde düzenlenir; uygulamaya yüklenmez veya kopyalanmaz. Düzen: kişi grubu / yıl / ay / etkinlik. Önce planı inceleyip kaynakta taşımayı onaylayın.')
        description.setWordWrap(True)
        # İki Aşamalı Güvenli Tasnif Bilgi Rozeti
        steps_box = QHBoxLayout()
        step1_badge = QLabel('📋 <b>1. Aşama: Sanal Planlama</b><br><small style="color: #666;">Katalog simüle edilir. Diskte hiçbir dosya taşınmaz veya silinmez.</small>')
        step1_badge.setStyleSheet('background: #EDE8DF; padding: 8px 12px; border-radius: 8px;')
        step2_badge = QLabel('📁 <b>2. Aşama: Kaynakta Taşıma</b><br><small style="color: #666;">Yalnızca işaretlediğiniz onaylı dosyalar taşınır. Geri alınabilir.</small>')
        step2_badge.setStyleSheet('background: #EDE8DF; padding: 8px 12px; border-radius: 8px;')
        steps_box.addWidget(step1_badge, 1)
        steps_box.addWidget(step2_badge, 1)
        layout.addLayout(steps_box)

        actions=QHBoxLayout()
        self.scope=QComboBox()
        self.scope.addItem('Tüm arşivler',None)
        for aid,name,kind,location in getattr(owner,'work_archives',owner.archives):
            self.scope.addItem(name,aid)
        index=self.scope.findData(owner.source_combo.currentData())
        self.scope.setCurrentIndex(max(0,index))
        self.build=QPushButton('1. Adım: Plan Hazırla (Simülasyon)')
        self.build.setObjectName('MizansenPrimary')
        self.build.clicked.connect(self.build_plan)
        self.export=QPushButton('Planı Dışa Aktar')
        self.export.clicked.connect(self.export_plan)
        self.apply=QPushButton('2. Adım: Seçilenleri Kaynakta Taşı')
        self.apply.setObjectName('MizansenPrimary')
        self.apply.setStyleSheet('font-weight: 600;')
        self.apply.clicked.connect(self.apply_plan)
        self.stop=QPushButton('Durdur')
        self.stop.clicked.connect(self.stop_job)
        self.undo=QPushButton('Tasnifi Geri Al')
        self.undo.clicked.connect(self.undo_plan)
        for widget in (self.scope,self.build,self.export,self.apply,self.stop,self.undo):
            actions.addWidget(widget)
        layout.addLayout(actions)
        self.summary=QLabel('ℹ️ Henüz plan oluşturulmadı. Bir arşiv seçip "1. Adım: Plan Hazırla" butonuna tıklayın. (Dosyalar taşınmaz)')
        self.summary.setStyleSheet('background: #FFFCF7; border: 1px solid #E7DFD2; border-radius: 8px; padding: 8px;')
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.filter=QComboBox()
        self.filter.addItems(['Tümü','Hazır','Öneri','İncele','Çelişkili','Belirsiz','Erişilemiyor','Kaynak değişmiş','Zaten düzenli'])
        edits=QHBoxLayout()
        self.date=QLineEdit()
        self.date.setPlaceholderText('Seçili satırlara tarih: 2024-06-15')
        self.approve=QPushButton('Tarihi Onayla')
        self.approve.clicked.connect(self.approve_date)
        self.event_input=QLineEdit()
        self.event_input.setPlaceholderText('İsteğe bağlı etkinlik klasörü')
        self.event_button=QPushButton('Etkinliği Güncelle')
        self.event_button.clicked.connect(self.change_event)
        self.select=QPushButton('Hazır Olanları Seç')
        self.select.clicked.connect(self.select_ready)
        self.proposals=QPushButton('Görünen Önerileri Seç')
        self.proposals.clicked.connect(self.select_proposals)
        self.clear=QPushButton('Seçimi Temizle')
        self.clear.clicked.connect(self.clear_checked)
        choices=QHBoxLayout()
        choices.addWidget(QLabel('Göster:'))
        for widget in (self.filter,self.select,self.proposals,self.clear):
            choices.addWidget(widget)
        choices.addStretch()
        layout.addLayout(choices)
        for widget in (self.date,self.approve,self.event_input,self.event_button):
            edits.addWidget(widget)
        layout.addLayout(edits)
        splitter=QSplitter(Qt.Orientation.Horizontal)
        self.tree=QTreeWidget()
        self.tree.setHeaderLabel('Oluşturulacak klasörler')
        splitter.addWidget(self.tree)
        self.table=QTableView()
        self.model=PlanModel(self)
        self.proxy=QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.model)
        self.proxy.setFilterKeyColumn(4)
        self.table.setModel(self.proxy)
        self.filter.currentTextChanged.connect(lambda text:self.proxy.setFilterRegularExpression('' if text=='Tümü' else '^'+text+'$'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(6,360)
        self.table.setColumnWidth(0,45)
        self.table.setColumnWidth(1,170)
        self.table.setColumnWidth(2,180)
        self.table.setColumnWidth(3,100)
        self.table.setColumnWidth(4,100)
        self.table.setColumnWidth(5,180)
        self.table.selectionModel().currentRowChanged.connect(self.show_target)
        splitter.addWidget(self.table)
        splitter.setSizes([240,1000])
        layout.addWidget(splitter,1)
        self.target_detail=QLineEdit()
        self.target_detail.setReadOnly(True)
        self.target_detail.setPlaceholderText('Hedef yolunu tam görmek için bir satır seçin.')
        layout.addWidget(self.target_detail)
        self.status=QLabel('Ay bilgisi olmayan ve çelişkili kayıtlar otomatik seçilmez. Tarih önerilerini kontrol ederek tek tek seçebilirsiniz.')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.scope.currentIndexChanged.connect(self.invalidate_plan)
        self.refresh_buttons()
        controls=getattr(owner,'workflow_controls',None)
        if controls: controls.attach_page(self)

    def refresh_buttons(self):
        busy=self.worker is not None
        self.scope.setEnabled(not busy)
        self.build.setEnabled(not busy)
        self.stop.setEnabled(busy)
        for widget in (self.export,self.filter,self.date,self.approve,self.event_input,self.event_button,self.select,self.proposals,self.clear):
            widget.setEnabled(not busy and self.plan is not None)
        self.table.setEnabled(not busy)
        self.apply.setEnabled(not busy and self.plan is not None and any(r['selected'] and not r.get('already') for r in self.plan['rows']))
        self.undo.setEnabled(not busy)

    def start_job(self,action,handler):
        content = getattr(self.owner, 'content_page', None)
        if content is not None and content.worker is not None:
            QMessageBox.information(self, 'Arşiv işlemi', 'Önce içerik analizinin veya çöp kutusu işleminin bitmesini bekleyin.')
            return
        if self.worker is not None:
            return
        self.worker=Job(action,self.owner)
        self.worker.progress.connect(self.status.setText)
        self.worker.ready.connect(handler)
        self.worker.failed.connect(self.job_error)
        self.worker.finished.connect(self.job_finished)
        self._top_states=[(w,w.isEnabled()) for w in (self.owner.scan_button,self.owner.add_button,self.owner.source_combo)]
        for widget,_ in self._top_states:
            widget.setEnabled(False)
        self.refresh_buttons()
        self.worker.start()

    def job_finished(self):
        worker=self.worker
        self.worker=None
        worker.deleteLater()
        for widget,enabled in self._top_states:
            widget.setEnabled(enabled)
        self.refresh_buttons()
        if self.closing:
            self.owner.close()

    def job_error(self,message):
        self.status.setText('İşlem tamamlanamadı: '+message)
        QMessageBox.warning(self,'Tasnif',message)

    def stop_job(self):
        if self.worker:
            self.worker.cancel.set()
            self.status.setText('Durdurma istendi. Devam eden dosya işlemi tamamlanınca duracak.')

    def build_plan(self):
        if self.owner.thread is not None:
            QMessageBox.information(self,'Tasnif','Önce devam eden arşiv taramasının bitmesini bekleyin.')
            return
        scope=self.scope.currentData()
        self.status.setText('Katalog ve tarih bilgileri analiz ediliyor…')
        allowed={a[0] for a in getattr(self.owner,'work_archives',self.owner.archives)}
        self.start_job(lambda cancel,progress:engine.build_plan(scope,archive_ids=allowed),self.plan_ready)

    def plan_ready(self,plan):
        self.plan=plan
        self.render()
        self.status.setText('Plan hazır. Fotoğraflar henüz taşınmadı. Çelişkili/belirsiz tarihler için satırı seçip doğru tarihi onaylayın.')

    def render(self):
        self.model.replace(self.plan['rows'])
        self.update_summary()

    def invalidate_plan(self):
        self.plan=None
        self.model.replace([])
        self.tree.clear()
        self.target_detail.clear()
        self.summary.setText('Arşiv seçimi değişti. Yeni bir tasnif planı hazırlayın.')
        self.refresh_buttons()

    def show_target(self,current,previous):
        if current.isValid() and self.plan:
            index=self.proxy.mapToSource(current).row()
            self.target_detail.setText(self.plan['rows'][index]['target'])
            self.target_detail.setCursorPosition(0)

    def update_summary(self):
        rows=self.plan['rows']
        selected=[r for r in rows if r['selected'] and not r.get('already')]
        counts=Counter(r['status'] for r in rows)
        detail_counts = ' · '.join(f'{k}: {v:,}' for k,v in counts.items())
        self.summary.setText(f"📋 <b>Sanal Plan Hazırlandı (Henüz dosya taşınmadı):</b> {len(rows):,} fotoğraf · <b>{len(selected):,} dosya taşınmak üzere seçili</b><br><small style='color: #555;'>Durumlar: {detail_counts}</small>")
        self.tree.clear()
        nodes={}
        for row in selected:
            parts=[row['archive_name']]+list(PurePosixPath(row['relative']).parts[:-1])
            parent=None
            for i,part in enumerate(parts):
                key=(row['archive_id'],*parts[:i+1])
                if key not in nodes:
                    item=QTreeWidgetItem([part])
                    if parent:
                        parent.addChild(item)
                    else:
                        self.tree.addTopLevelItem(item)
                    nodes[key]=item
                parent=nodes[key]
        self.tree.expandToDepth(1)
        self.refresh_buttons()

    def selected_rows(self):
        return [self.plan['rows'][self.proxy.mapToSource(i).row()] for i in self.table.selectionModel().selectedRows()]

    def approve_date(self):
        rows=self.selected_rows()
        try:
            if not rows:
                raise ValueError('Önce tabloda tarih atanacak satırları seçin.')
            # Validate before changing any row.
            value=self.date.text().strip()
            if not engine.valid_date(value) or len(value)!=10:
                raise ValueError('YYYY-AA-GG biçiminde geçerli bir tarih girin.')
            for row in rows:
                if row['status'] not in ('Erişilemiyor','Kaynak değişmiş'):
                    engine.approve_date(row,value)
            self.render()
        except ValueError as exc:
            QMessageBox.information(self,'Tarih onayı',str(exc))

    def change_event(self):
        value=self.event_input.text().strip()
        rows=self.selected_rows()
        if not value or not rows:
            QMessageBox.information(self,'Etkinlik','Bir klasör adı girip tabloda ilgili satırları seçin.')
            return
        for row in rows:
            row['event']=engine.safe_name(value)
            engine.set_target(row)
        self.render()

    def select_ready(self):
        for row in self.plan['rows']:
            row['selected']=row['status']=='Hazır' and not row.get('already')
        self.render()

    def select_proposals(self):
        rows=[self.plan['rows'][self.proxy.mapToSource(self.proxy.index(i,0)).row()] for i in range(self.proxy.rowCount())]
        proposals=[r for r in rows if r['status']=='Öneri' and not r.get('already')]
        if not proposals:
            QMessageBox.information(self,'Tarih önerileri','Bu görünümde seçilecek dosya adı tarih önerisi yok.')
            return
        if self.confirm('Dosya adı tarih önerileri',f'Görünümdeki {len(proposals)} fotoğrafın dosya adından çıkarılan tarihlerini kontrol ettiniz mi? Onaylarsanız bu kayıtlar taşıma seçimine eklenir. Çelişkili/belirsiz kayıtlar seçilmez.','Önerileri Seç'):
            for row in proposals:
                row['selected']=True
            self.render()

    def clear_checked(self):
        for row in self.plan['rows']:
            row['selected']=False
        self.render()

    def export_plan(self):
        target,_=QFileDialog.getSaveFileName(self,'Tasnif planını kaydet','tasnif_plani.csv','CSV (*.csv)')
        if not target:
            return
        try:
            with Path(target).open('w',newline='',encoding='utf-8-sig') as f:
                writer=csv.writer(f,delimiter=';')
                writer.writerow(['Seçili','Arşiv','Kaynak','Tarih','Durum','Gerekçe','Hedef'])
                for r in self.plan['rows']:
                    writer.writerow([r['selected'],r['archive_name'],r['source'],r['chosen_date'],r['status'],r['reason'],r['target']])
            self.status.setText('Plan dışa aktarıldı: '+target)
        except OSError as exc:
            self.job_error(str(exc))

    def confirm(self,title,text,yes):
        box=QMessageBox(QMessageBox.Icon.Question,title,text,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,self)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        box.button(QMessageBox.StandardButton.Yes).setText(yes)
        box.button(QMessageBox.StandardButton.No).setText('Vazgeç')
        return box.exec()==QMessageBox.StandardButton.Yes

    def apply_plan(self):
        if not self.plan or self.worker:
            return
        selected=[r for r in self.plan['rows'] if r['selected'] and not r.get('already')]
        if not selected:
            return
        counts=Counter(r['archive_name'] for r in selected)
        text=f"{len(selected):,} fotoğraf plan tablosunda gösterilen hedeflere taşınacak.\n\n"+'\n'.join(f'{name}: {count:,} fotoğraf' for name,count in counts.items())+'\n\nDüzen: Yıl / Ay / etkinlik klasörü.\nDosya içeriği değişmez; işlem kaydı ve veritabanı yedeği alınır.'
        if any(r['kind']=='google_drive' for r in selected):
            text+='\n\nGoogle Drive içinde taşıma için Google düzenleme izni istenebilir.'
        if not self.confirm('Tasnif planını uygula',text,'Klasörleri Oluştur ve Taşı'):
            return
        plan=copy.deepcopy(self.plan)
        plan['id']=engine.uuid.uuid4().hex
        self.status.setText('Onaylanan plan uygulanıyor…')
        self.start_job(lambda cancel,progress:engine.execute_plan(plan,cancel,progress),self.applied)

    def applied(self,result):
        self.last_journal=result['journal']
        self.plan=None
        self.model.replace([])
        self.tree.clear()
        self.summary.setText(f"Taşınan: {result['moved']} · Hata: {result['failed']}"+(' · İşlem durduruldu' if result['cancelled'] else ''))
        self.status.setText('İşlem kaydı: '+result['journal'])
        self.owner.source_changed()
        from .workflow_controls import request_refresh
        request_refresh(self.owner)
        if result['errors']:
            QMessageBox.warning(self,'Tasnif sonucu','\n'.join(result['errors'][:12])+'\n\nAyrıntılar işlem kaydında.')

    def undo_plan(self):
        if self.worker:
            return
        directory=str(engine.REPORTS)
        path,_=QFileDialog.getOpenFileName(self,'Geri alınacak tasnif kaydını seç',self.last_journal or directory,'Tasnif işlem kaydı (*.jsonl)')
        if not path:
            return
        try:
            events=engine.read_journal(path)
            names={e['row']['uid']:e['row']['name'] for e in events if e.get('type') in ('intent','moved')}
            undone={e['uid'] for e in events if e.get('type')=='undone'}
            count=len(set(names)-undone)
            if not count:
                raise ValueError('Bu kayıtta geri alınacak işlem yok.')
        except (OSError,ValueError,KeyError) as exc:
            self.job_error(str(exc))
            return
        if not self.confirm('Tasnifi geri al',f'{count} dosya için eski konuma dönüş denenecek. Değişmiş dosyalar ve dolu hedefler atlanır. Oluşturulan klasörler silinmez.\n\nKayıt: {Path(path).name}','Eski Konumlara Geri Al'):
            return
        self.start_job(lambda cancel,progress:engine.undo_run(path,cancel,progress),self.undone)

    def undone(self,result):
        self.plan=None
        self.model.replace([])
        self.tree.clear()
        self.summary.setText(f"Geri alınan: {result['restored']} · Hata: {result['failed']}")
        self.status.setText('Geri alma kaydı: '+result['journal'])
        self.owner.source_changed()
        from .workflow_controls import request_refresh
        request_refresh(self.owner)
        if result['errors']:
            QMessageBox.warning(self,'Geri alma sonucu','\n'.join(result['errors'][:12]))


def install_sorting(window):
    button=QPushButton('Fotoğrafları Klasörle')
    button.setObjectName('NavButton')
    button.setProperty('active',False)
    sidebar=window.nav_buttons['Tarih'].parentWidget()
    layout=sidebar.layout()
    index=layout.indexOf(window.nav_buttons['Tarih'])
    layout.insertWidget(index+1,button)
    window.nav_buttons['Tasnif']=button
    def open_page():
        if not hasattr(window,'sorting_page'):
            window.sorting_page=SortingPage(window)
            window.sorting_page_index=window.pages.addWidget(window.sorting_page)
        window.pages.setCurrentIndex(window.sorting_page_index)
        window.set_active_nav('Tasnif')
    button.clicked.connect(open_page)
