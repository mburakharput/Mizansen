"""Content group cards, image review, filing and confirmed recycle actions."""
import copy
import os
from collections import Counter
from pathlib import Path
from PySide6.QtCore import Qt,QSize,QUrl,QTimer
from PySide6.QtGui import QIcon,QDesktopServices
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,
    QListWidget,QListWidgetItem,QSplitter,QMessageBox,QFileDialog,QLineEdit,QAbstractItemView)
from . import tr_dialogs
from . import content_engine as engine
from . import database
from . import face_ui
from .catalog_search import normalized
from .review_filter import filter_review_rows, build_review_search_index
from .review_group_cache import build_group_cache, cached_group_members
from .sorting_page import Job


class _GroupListWidget(QListWidget):
    def __init__(self, on_reorder, parent=None):
        super().__init__(parent)
        self._on_reorder = on_reorder
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)

    def dropEvent(self, event):
        source = self.currentItem()
        target = self.itemAt(event.position().toPoint())
        if source is None or target is None or source is target:
            event.ignore()
            return
        src_code = source.data(Qt.ItemDataRole.UserRole)
        dst_code = target.data(Qt.ItemDataRole.UserRole)
        if not src_code or not dst_code or src_code == dst_code:
            event.ignore()
            return
        pos = self.dropIndicatorPosition()
        if pos == QAbstractItemView.DropIndicatorPosition.BelowItem:
            place_after = True
        elif pos == QAbstractItemView.DropIndicatorPosition.AboveItem:
            place_after = False
        else:
            rect = self.visualItemRect(target)
            place_after = event.position().toPoint().y() >= rect.center().y()
        event.accept()
        if self._on_reorder:
            self._on_reorder(src_code, dst_code, place_after)


class ContentPage(QWidget):
    def __init__(self,owner):
        super().__init__(owner)
        self.owner=owner
        self.worker=None
        self.job_kind=None
        self.closing=False
        self.items=[]
        self.members=[]
        self.group_cache={}
        self.review_search_index={}
        self.member_index={}
        self.group='review'
        self.pending_only=False
        self.review_search=''
        self.limit=100
        self.last_journal=None
        layout=QVBoxLayout(self)
        title=QLabel('İçeriğine göre akıllı gruplar')
        title.setObjectName('SectionHeading')
        layout.addWidget(title)
        note=QLabel('Fotoğraflar kaynak klasörde kalır; bu ekran gelişmiş grup ve önizleme aracıdır. Kişileri Tanıt ile örnek yüzler ekleyin, Yüzleri Eşleştir ile önerileri oluşturun. Tüm öneriler onayınızı bekler.')
        note.setWordWrap(True)
        layout.addWidget(note)
        actions=QHBoxLayout()
        self.scope=QComboBox()
        self.scope.addItem('Tüm arşivler',None)
        for aid,name,kind,location in getattr(owner,'work_archives',owner.archives):
            self.scope.addItem(name,aid)
        self.scope.setCurrentIndex(max(0,self.scope.findData(owner.source_combo.currentData())))
        self.add=QPushButton('İşlem Klasörü Aç')
        self.add.clicked.connect(self.add_folder)
        self.prepare_model=QPushButton('⬇  Görsel Modeli Hazırla')
        self.prepare_model.setToolTip('Gerekli model eksikse indirir, SHA-256 ile doğrular ve bu bilgisayarda kalıcı saklar.')
        self.prepare_model.clicked.connect(self.prepare_visual_model)
        self.analyze=QPushButton('Analiz Et / Devam Et')
        self.analyze.setObjectName('MizansenPrimary')
        self.analyze.clicked.connect(self.analyze_scope)
        self.stop=QPushButton('Durdur')
        self.stop.clicked.connect(self.stop_job)
        self.reconcile=QPushButton('Çöp İşlemlerini Güncelle')
        self.reconcile.clicked.connect(lambda:self.start_job(lambda cancel,progress:engine.reconcile_pending(cancel=cancel,progress=progress),self.reconciled))
        for widget in (self.scope,self.add,self.prepare_model,self.analyze,self.stop,self.reconcile):
            actions.addWidget(widget)
        layout.addLayout(actions)
        face_actions=QHBoxLayout()
        self.face_enroll=QPushButton('Kişileri Tanıt')
        self.face_enroll.clicked.connect(lambda:face_ui.manage(self))
        self.face_match=QPushButton('Yüzleri Eşleştir')
        self.face_match.clicked.connect(lambda:face_ui.identify(self))
        face_actions.addWidget(self.face_enroll)
        face_actions.addWidget(self.face_match)
        face_actions.addStretch()
        layout.addLayout(face_actions)
        self.summary=QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        splitter=QSplitter(Qt.Orientation.Horizontal)
        self.groups=_GroupListWidget(self._reorder_group)
        self.groups.setMinimumWidth(235)
        self.groups.setMaximumWidth(300)
        self.groups.setSpacing(2)
        self._people_expanded=False
        self._group_hierarchy=None
        self.groups.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.groups.customContextMenuRequested.connect(self._show_group_context_menu)
        self.groups.setToolTip('Sıralamak için tutup aşağı/yukarı sürükleyin. Alt grup yapmak veya yeni grup eklemek için sağ tıklayın.')
        self.groups.currentItemChanged.connect(self.choose_group)
        self.groups.itemClicked.connect(self._on_group_item_clicked)
        splitter.addWidget(self.groups)
        right=QWidget()
        right_layout=QVBoxLayout(right)
        self.group_title=QLabel()
        self.group_title.setObjectName('SectionHeading')
        right_layout.addWidget(self.group_title)
        self.pending_toggle=QPushButton('Yalnızca onay bekleyenleri göster')
        self.pending_toggle.setCheckable(True)
        self.pending_toggle.toggled.connect(self.filter_pending)
        right_layout.addWidget(self.pending_toggle)
        self.review_search_input=QLineEdit()
        self.review_search_input.setPlaceholderText('Bu grupta dosya adına veya konumuna göre ara…')
        self.review_search_input.setClearButtonEnabled(True)
        self.review_search_timer=QTimer(self)
        self.review_search_timer.setSingleShot(True)
        self.review_search_timer.setInterval(250)
        self.review_search_timer.timeout.connect(self.apply_search)
        self.review_search_input.textChanged.connect(self.filter_search)
        right_layout.addWidget(self.review_search_input)
        self.photos=QListWidget()
        self.photos.setViewMode(QListWidget.ViewMode.IconMode)
        self.photos.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.photos.setMovement(QListWidget.Movement.Static)
        self.photos.setIconSize(QSize(155,120))
        self.photos.setGridSize(QSize(185,165))
        self.photos.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.photos.setWordWrap(True)
        self.photos.itemDoubleClicked.connect(lambda item: owner.open_media_record(item.data(Qt.ItemDataRole.UserRole), [self.photos.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.photos.count())]))
        self.photos.currentItemChanged.connect(self.show_details)
        right_layout.addWidget(self.photos,1)
        self.detail=QLabel('Bir fotoğraf seçince analiz gerekçesi burada görünür.')
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.detail.setWordWrap(True)
        right_layout.addWidget(self.detail)
        self.best_shot=QPushButton('Seçilen seride en net kareyi öner')
        self.best_shot.setToolTip('Aynı çekim serisinden 2–20 kare seçin. Yalnızca önerir; fotoğraf silmez.')
        self.best_shot.clicked.connect(self.suggest_best_shot)
        right_layout.addWidget(self.best_shot)
        self.more=QPushButton('Sonraki 100 fotoğrafı göster')
        self.more.clicked.connect(self.show_more)
        right_layout.addWidget(self.more)
        splitter.addWidget(right)
        splitter.setSizes([250,1000])
        layout.addWidget(splitter,1)
        edits=QHBoxLayout()
        self.destination=QComboBox()
        for code,name in engine.GROUPS.items():
            self.destination.addItem(name,code)
        self.assign=QPushButton('Seçilenlerin Grubunu Değiştir')
        self.assign.clicked.connect(self.assign_selected)
        self.approve_selected=QPushButton('Seçilenleri Onayla')
        self.approve_selected.clicked.connect(self.approve_selected_items)
        self.approve=QPushButton('Bu Grubu Onayla')
        self.approve.clicked.connect(self.approve_group)
        self.file=QPushButton('Bu Grubu Kaynakta Klasörle')
        self.file.clicked.connect(self.file_group)
        for widget in (self.destination,self.assign,self.approve_selected,self.approve,self.file):
            edits.addWidget(widget)
        layout.addLayout(edits)
        deletes=QHBoxLayout()
        self.trash=QPushButton('Grubu Sil → Çöp Kutusu')
        self.trash.setStyleSheet('QPushButton { background: #F3E1DA; color: #813F31; border: 1px solid #E1C6BB; border-radius: 12px; padding: 10px 16px; } QPushButton:hover { background: #EBD0C5; }')
        self.trash.clicked.connect(self.trash_group)
        self.trash_selected=QPushButton('Seçilenleri Çöp Kutusuna Taşı')
        self.trash_selected.clicked.connect(lambda:self.trash_group(selected_only=True))
        self.open_bin=QPushButton('Çöp Kutusunu Aç')
        self.open_bin.clicked.connect(self.open_trash)
        self.restore=QPushButton('Silme İşlemini Geri Al')
        self.restore.clicked.connect(self.restore_trash)
        deletes.addWidget(self.trash)
        deletes.addWidget(self.trash_selected)
        deletes.addStretch()
        deletes.addWidget(self.restore)
        deletes.addWidget(self.open_bin)
        layout.addLayout(deletes)
        self.status=QLabel('Henüz analiz yapılmadıysa bir arşiv seçin veya WhatsApp fotoğraf klasörünü ekleyin.')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.scope.currentIndexChanged.connect(self.reload)
        self.reload()
        controls=getattr(owner,'workflow_controls',None)
        if controls: controls.attach_page(self)

    def busy(self):
        return self.worker is not None

    def buttons(self):
        busy=self.busy()
        for widget in (self.scope,self.add,self.prepare_model,self.analyze,self.reconcile,self.destination,self.groups,self.face_enroll,self.face_match):
            widget.setEnabled(not busy)
        for widget in (self.assign,self.approve_selected,self.approve,self.file,self.trash,self.trash_selected):
            widget.setEnabled(not busy and bool(self.members))
        self.best_shot.setEnabled(not busy and bool(self.members))
        self.stop.setEnabled(busy)
        self.restore.setEnabled(not busy)

    def start_job(self,action,handler,kind=None):
        if self.busy():
            return
        sorting=getattr(self.owner,'sorting_page',None)
        if self.owner.thread is not None or (sorting is not None and sorting.worker is not None):
            QMessageBox.information(self,'Arşiv işlemi','Önce devam eden tarama veya tasnif işlemini bitirin.')
            return
        self.worker=Job(action,self.owner)
        self.job_kind=kind
        self.worker.progress.connect(self.status.setText)
        self.worker.ready.connect(handler)
        self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self.finished)
        self._states=[(w,w.isEnabled()) for w in (self.owner.source_combo,self.owner.add_button,self.owner.scan_button)]
        for widget,_ in self._states:
            widget.setEnabled(False)
        self.buttons()
        self.worker.start()

    def finished(self):
        worker=self.worker
        self.worker=None
        self.job_kind=None
        worker.deleteLater()
        for widget,enabled in self._states:
            widget.setEnabled(enabled)
        archive=self.owner.current_archive()
        self.owner.scan_button.setEnabled(bool(archive and archive[2]=='local'))
        self.buttons()
        self.owner._search_tags_signature=None
        from .workflow_controls import request_refresh
        request_refresh(self.owner)
        if self.closing:
            self.owner.close()

    def failed(self,message):
        self.reload()
        self.status.setText('')
        from .toast import show_toast
        show_toast(self.owner, 'İşlem tamamlanamadı: '+message, kind='error', title='Akıllı Gruplar')

    def stop_job(self):
        if self.worker:
            self.worker.cancel.set()
            self.status.setText('Durdurma istendi. Devam eden görsel/çöp kutusu adımı tamamlanınca duracak; tamamlanan analizler saklanır.')

    def reload(self):
        self.owner._search_tags_signature = None
        allowed={a[0] for a in getattr(self.owner,'work_archives',self.owner.archives)}
        self.items=[item for item in engine.all_items(self.scope.currentData()) if item["payload"]["archive_id"] in allowed]
        self.groups.blockSignals(True)
        self.groups.clear()
        active=sum(r['state']=='active' for r in self.items)
        pending=sum(r['state']=='pending_trash' for r in self.items)
        self.group_cache=build_group_cache(self.items,engine.GROUPS,engine.group_members)
        self.review_search_index={code:build_review_search_index(rows)
                                  for code,rows in self.group_cache.items()}
        from .group_rules import load_custom_groups, load_group_order, load_hierarchy, parent_of, rollup_members
        self._group_hierarchy=load_hierarchy()
        saved_order=load_group_order()
        order_pos={c:i for i,c in enumerate(saved_order)}
        custom_groups=load_custom_groups()
        # Sync custom groups into engine.GROUPS so every dropdown/handler sees them
        for c_code in list(engine.GROUPS.keys()):
            if c_code.startswith('custom_') and c_code not in custom_groups:
                engine.GROUPS.pop(c_code,None)
        for c_code,c_name in custom_groups.items():
            engine.GROUPS[c_code]=c_name
        hierarchy=self._group_hierarchy
        icons={
            'people':'🧍',
            'self':'👤', 'spouse':'💑', 'couple':'💞',
            'mother':'👩', 'father':'👨', 'child':'🧒', 'sibling':'🧑‍🤝‍🧑', 'relative':'🏡',
            'family':'👨‍👩‍👧', 'friends':'👥', 'mixed':'🤝', 'other_people':'🙂',
            'screenshots':'📱', 'documents':'📄', 'memes':'💬', 'scenery':'🌄',
            'animals':'🐾', 'food':'🍽️', 'objects':'📦', 'review':'🔍',
        }
        sub_people={'self','spouse','couple','mother','father','child','sibling','relative','family','friends','mixed','other_people'}
        # Build display order so children nest under parents and detached groups move cleanly away.
        all_codes=list(engine.GROUPS.keys())
        assigned_children={c for chs in hierarchy.values() for c in chs if c in engine.GROUPS}
        ordered_entries=[]
        emitted=set()
        def _append(code,depth):
            if code in emitted or code not in engine.GROUPS:
                return
            emitted.add(code)
            ordered_entries.append((code,depth))
            for ch in hierarchy.get(code,[]):
                if ch in engine.GROUPS:
                    _append(ch,depth+1)
        # Emit top-level non-person & person roots with children first, then detached custom/unparented groups.
        roots=[c for c in all_codes if c not in assigned_children]
        primary_roots=[c for c in roots if c in ('people','self','spouse','couple','family','friends','mixed','other_people')]
        detached_people=[c for c in roots if c in ('mother','father','child','sibling','relative')]
        other_roots=[c for c in roots if c not in primary_roots and c not in detached_people]
        combined_roots=primary_roots + detached_people + other_roots
        default_pos={c:i for i,c in enumerate(combined_roots)}
        combined_roots.sort(key=lambda c: (0, order_pos[c]) if c in order_pos else (1, default_pos[c]))
        for code in combined_roots:
            _append(code,0)
        for code in all_codes:
            _append(code,0)
        for code,depth in ordered_entries:
            name=engine.GROUPS[code]
            members=rollup_members(self.group_cache,code,hierarchy)
            icon_txt=icons.get(code,'🏷️' if code.startswith('custom_') else '📁')
            if code=='people':
                caret='▾ ' if self._people_expanded else '▸ '
                item=QListWidgetItem(f'{caret}{icon_txt}  {name}  ({len(members)})')
            elif depth>0:
                indent='   '*(depth+1)+'↳ '
                item=QListWidgetItem(f'{indent}{icon_txt}  {name}  ({len(members)})')
            else:
                prefix='   ↳ ' if code in sub_people else ''
                item=QListWidgetItem(f'{prefix}{icon_txt}  {name}  ({len(members)})')
            item.setData(Qt.ItemDataRole.UserRole,code)
            cover=next((r.get('thumbnail') for r in members if r.get('thumbnail')),None)
            if cover:
                item.setIcon(QIcon(cover))
            self.groups.addItem(item)
            owner_parent=parent_of(code,hierarchy)
            if code in sub_people or owner_parent in sub_people or (code in detached_people):
                item.setHidden(not self._people_expanded)
            if code==self.group:
                self.groups.setCurrentItem(item)
        self.groups.blockSignals(False)
        self.summary.setText(f'{active} analiz edilmiş fotoğraf · {pending} sonucu kontrol edilecek çöp işlemi. Aynı fotoğraf birden fazla etikette görünebilir.')
        self.show_members()

    def _show_group_context_menu(self,pos):
        item=self.groups.itemAt(pos)
        if item is None:
            return
        code=item.data(Qt.ItemDataRole.UserRole)
        if not code:
            return
        from PySide6.QtWidgets import QMenu
        from .group_rules import load_hierarchy, parent_of
        hierarchy=load_hierarchy()
        menu=QMenu(self.groups)
        add_new=menu.addAction(f"➕ '{engine.GROUPS.get(code,code)}' altına yeni grup ekle…")
        add_new.triggered.connect(lambda _checked=False,p=code: self._create_custom_subgroup(p))
        if code!='people':
            sub=menu.addMenu('Alt grup olarak taşı')
            parent_candidates=['family','friends','mixed','people','self','spouse','other_people']
            for target in parent_candidates:
                if target==code or target not in engine.GROUPS:
                    continue
                action=sub.addAction(engine.GROUPS[target])
                action.triggered.connect(lambda _checked=False,c=code,t=target: self._assign_subgroup(c,t))
            current_parent=parent_of(code,hierarchy)
            if current_parent is not None:
                menu.addSeparator()
                detach=menu.addAction(f"'{engine.GROUPS.get(current_parent,current_parent)}' altından çıkar")
                detach.triggered.connect(lambda _checked=False,c=code: self._assign_subgroup(c,None))
            if str(code).startswith('custom_'):
                menu.addSeparator()
                rm=menu.addAction('🗑️ Özel grubu sil')
                rm.triggered.connect(lambda _checked=False,c=code: self._delete_custom_subgroup(c))
        menu.exec(self.groups.viewport().mapToGlobal(pos))

    def _reorder_group(self,source_code,target_code,place_after=False):
        from .group_rules import reorder_group
        current_order=[self.groups.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.groups.count())]
        if reorder_group(source_code,target_code,place_after=place_after,current_order=current_order):
            self.reload()

    def _create_custom_subgroup(self,parent_code):
        from .group_rules import add_custom_group
        from .toast import show_toast
        name,ok=tr_dialogs.get_text(
            self,
            'Yeni Grup Ekle',
            f"'{engine.GROUPS.get(parent_code,parent_code)}' altına eklenecek grup adı:",
        )
        if not ok or not name.strip():
            return
        code,clean=add_custom_group(name,parent_code=parent_code)
        if code:
            if parent_code in ('people','family','friends','mixed','self','spouse','other_people'):
                self._people_expanded=True
            show_toast(self.owner,f"'{clean}' → '{engine.GROUPS.get(parent_code,parent_code)}' altına eklendi.",kind='success',title='Yeni Grup')
            self.reload()

    def _delete_custom_subgroup(self,code):
        from .group_rules import delete_custom_group
        from .toast import show_toast
        label=engine.GROUPS.get(code,code)
        if delete_custom_group(code):
            if self.group==code:
                self.group='review'
            show_toast(self.owner,f"'{label}' grubu silindi.",kind='info',title='Grup Silindi')
            self.reload()

    def _assign_subgroup(self,child_code,new_parent):
        from .group_rules import set_parent_group
        from .toast import show_toast
        _,ok=set_parent_group(child_code,new_parent,hierarchy=self._group_hierarchy)
        if not ok:
            show_toast(self.owner,'Bu taşıma döngü oluşturacağı için engellendi.',kind='warning',title='Grup Düzeni')
            return
        if new_parent is None:
            msg=f"'{engine.GROUPS.get(child_code,child_code)}' alt gruptan çıkarıldı."
        else:
            msg=f"'{engine.GROUPS.get(child_code,child_code)}' → '{engine.GROUPS.get(new_parent,new_parent)}' altına eklendi."
        show_toast(self.owner,msg,kind='success',title='Grup Düzeni')
        self.reload()

    def _on_group_item_clicked(self,item):
        if item is None:
            return
        if item.data(Qt.ItemDataRole.UserRole)=='people':
            from .group_rules import load_hierarchy, parent_of
            hierarchy=self._group_hierarchy or load_hierarchy()
            self._people_expanded=not self._people_expanded
            sub_people={'self','spouse','couple','mother','father','child','sibling','relative','family','friends','mixed','other_people'}
            for idx in range(self.groups.count()):
                row=self.groups.item(idx)
                code=row.data(Qt.ItemDataRole.UserRole)
                if code=='people':
                    txt=row.text()
                    if txt.startswith(('▾ ','▸ ')):
                        txt=txt[2:]
                    row.setText(('▾ ' if self._people_expanded else '▸ ')+txt)
                elif code in sub_people or parent_of(code,hierarchy) in sub_people:
                    row.setHidden(not self._people_expanded)

    def choose_group(self,current,previous=None):
        if current is not None:
            self.group=current.data(Qt.ItemDataRole.UserRole)
            self.limit=100
            self.show_members()

    def filter_pending(self, checked):
        self.pending_only=checked
        self.limit=100
        self.show_members()

    def filter_search(self, text):
        self.review_search=normalized(text).strip()
        self.review_search_timer.start()

    def apply_search(self):
        self.limit=100
        self.show_members()

    def show_members(self):
        self.members=filter_review_rows(
            cached_group_members(self.group_cache,self.group),
            self.pending_only, self.review_search,
            self.review_search_index.get(self.group))
        self.member_index={row['uid']:row for row in self.members}
        self.group_title.setToolTip(f'Filtrelenen toplam sonuç: {len(self.members)}. İlk {min(self.limit,len(self.members))} fotoğraf gösterilir.')
        self.group_title.setText(engine.GROUPS[self.group]+f' · {len(self.members)} fotoğraf')
        self.approve.setText(
            'Filtrelenmiş Sonuçları Onayla'
            if self.pending_only or self.review_search else 'Bu Grubu Onayla')
        self.approve.setToolTip(
            f'Bu görünümde eşleşen {len(self.members)} fotoğrafın kategori önerisini onaylar; dosya taşımaz.')

        self.photos.clear()
        self.detail.setText('Bir fotoğraf seçince analiz gerekçesi burada görünür.')
        self.append_photo_items(0, min(self.limit, len(self.members)))
        self.more.setEnabled(len(self.members)>self.limit)
        self.more.setText(f'Sonraki 100 fotoğrafı göster · {min(self.limit,len(self.members))}/{len(self.members)}')
        self.buttons()

    def append_photo_items(self, start, end):
        # Extend the visible page without recreating existing thumbnail widgets.
        for row in self.members[start:end]:
            payload=row['payload']
            record=dict(content_uid=row['uid'],name=payload['name'],path=payload['source'],kind='Fotoğraf',cloud=payload['kind']=='google_drive',
                source=payload['archive_name'],folder=payload['folder'],size=row['stamp'].get('size',0),date=payload.get('metadata',''),modified_time=row['stamp'].get('modified',''))
            item=QListWidgetItem(QIcon(row.get('thumbnail') or ''),payload['name'])
            item.setData(Qt.ItemDataRole.UserRole,record)
            item.setToolTip(row['reason']+'\n'+payload['archive_name']+'\n'+payload['source'])
            self.photos.addItem(item)

    def suggest_best_shot(self):
        ids={item.data(Qt.ItemDataRole.UserRole)['content_uid'] for item in self.photos.selectedItems()}
        rows=[row for row in self.members if row['uid'] in ids]
        if not 2 <= len(rows) <= 20:
            QMessageBox.information(self,'Çekim serisi','Aynı çekimden 2–20 fotoğraf seçin.')
            return
        from .photo_series import best_comparable_shot
        def action(cancel,progress):
            return best_comparable_shot(rows,cancel)
        def ready(uid):
            if uid is None:
                self.status.setText('Karşılaştırma iptal edildi.')
                return
            self.photos.clearSelection()
            for index in range(self.photos.count()):
                item=self.photos.item(index)
                if item.data(Qt.ItemDataRole.UserRole)['content_uid']==uid:
                    self.photos.setCurrentItem(item)
                    item.setSelected(True)
                    self.photos.scrollToItem(item)
                    self.status.setText('Bu serideki en net önizleme önerildi. Fotoğraflar korunur; son seçim sizindir.')
                    break
        self.start_job(action,ready)

    def show_more(self):
        if self.busy():
            return
        start=self.photos.count()
        end=min(start+100,len(self.members))
        if end<=start:
            self.more.setEnabled(False)
            return
        self.limit=end
        self.append_photo_items(start,end)
        self.more.setEnabled(end<len(self.members))
        self.more.setText(f'Sonraki 100 fotoğrafı göster · {end}/{len(self.members)}')

    def show_details(self,current,previous=None):
        if current is None:
            return
        uid=current.data(Qt.ItemDataRole.UserRole)['content_uid']
        row=self.member_index.get(uid)
        if row is None:
            return
        self.detail.setText(('Kullanıcı onaylı' if row['reviewed'] else 'Model önerisi; doğruluk garantisi değildir')+' · '+row['reason']+'\n'+row['payload']['source'])

    def selected_items(self):
        uids={i.data(Qt.ItemDataRole.UserRole)['content_uid'] for i in self.photos.selectedItems()}
        return [self.member_index[uid] for uid in uids if uid in self.member_index]

    def confirm(self,title,message,yes):
        box=QMessageBox(QMessageBox.Icon.Question,title,message,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        box.button(QMessageBox.StandardButton.Yes).setText(yes)
        box.button(QMessageBox.StandardButton.No).setText('Vazgeç')
        return box.exec()==QMessageBox.StandardButton.Yes

    def prepare_visual_model(self, start_analysis=False):
        from .model_assets import missing_files, install_models, persistent_dir
        if self.busy():
            return False
        if not missing_files():
            self.status.setText('Görsel model hazır ve SHA-256 doğrulaması başarılı. Konum: ' + str(persistent_dir()))
            if start_analysis:
                self.analyze_scope()
            return True
        if not self.confirm('Görsel model gerekli',
            'Analiz için gereken CLIP modeli eksik veya doğrulanamıyor. '
            'Resmî model dosyaları indirilip SHA-256 ile doğrulansın mı? '
            'Dosyalar kalıcı kullanıcı klasöründe saklanır; fotoğraflar gönderilmez.',
            'Modeli indir'):
            self.status.setText('Model indirme kullanıcı tarafından iptal edildi.')
            return False
        self.status.setText('Görsel model indiriliyor ve doğrulanıyor…')
        self.start_job(lambda cancel, progress: install_models(progress),
                       (lambda _: self.analyze_scope()) if start_analysis
                       else (lambda _: self.status.setText('Görsel model indirildi ve doğrulandı. Analizi başlatabilirsiniz.')),
                       kind='model_download')
        return True

    def analyze_scope(self):
        from .model_assets import missing_files
        if missing_files():
            self.prepare_visual_model(start_analysis=True)
            return
        scope=self.scope.currentData()
        self.status.setText('Hızlı yerel görsel model hazırlanıyor…')
        allowed={a[0] for a in getattr(self.owner,'work_archives',self.owner.archives)}
        def run_selected_analysis(cancel, progress):
            # A folder selected on the guided home is registered but not scanned yet.
            # Scan it only after the user explicitly starts step 2.
            selected = next((a for a in database.list_archives() if a[0] == scope), None) if scope is not None else None
            if selected is not None and selected[2] == 'local':
                from .scanner import scan_archive
                progress('Seçili klasör taranıyor; orijinal dosyalar değiştirilmez…')
                count, errors, cancelled, missing = scan_archive(
                    selected[0], selected[3],
                    lambda amount: progress(f'Taranan medya: {amount}'), cancel)
                if cancelled or cancel.is_set():
                    return {'analyzed': 0, 'cached': 0, 'failed': errors,
                            'cancelled': True, 'scan_count': count}
                progress(f'Tarama tamamlandı: {count} kayıt; görsel analiz başlıyor…')
            result = face_ui.analyze_contents(scope, cancel, progress, archive_ids=allowed)
            return result
        self.start_job(run_selected_analysis, self.analyzed, kind="analysis")

    def analyzed(self,result):
        self.reload()
        self.status.setText(f"Yeni analiz: {result['analyzed']} · Önceki analiz: {result['cached']} · Hata: {result['failed']}"+(' · Durduruldu; devam edilebilir.' if result['cancelled'] else ' · Analiz tamamlandı.'))
        if result.get('faces'):
            face_result=result['faces']
            self.status.setText(self.status.text()+f" · Yüz işlemi: {face_result['matched']} · Seri önerisi: {face_result.get('series',0)} · Yüz hatası: {len(face_result['errors'])}")
        self.owner.source_changed()

    def choose_processing_folder(self):
        """Register a folder without scanning it; the user starts analysis separately."""
        if self.busy():
            return None
        folder=QFileDialog.getExistingDirectory(self, 'İşlenecek fotoğraf klasörünü seçin')
        if not folder:
            return None
        root=Path(folder).resolve()
        matching=next((a for a in database.list_archives() if a[2]=='local' and Path(a[3]).resolve()==root),None)
        aid=matching[0] if matching else database.add_archive(root.name or 'Fotoğraf klasörü','local',str(root))
        self.owner.refresh_sources()
        self.scope.blockSignals(True)
        self.scope.clear()
        self.scope.addItem('Tüm arşivler',None)
        for source_id,name,kind,location in self.owner.work_archives:
            self.scope.addItem(name,source_id)
        selected=self.scope.findData(aid)
        self.scope.setCurrentIndex(selected if selected>=0 else 0)
        self.scope.blockSignals(False)
        self.status.setText('Klasör seçildi. Analizi başlatmak için Analiz Et düğmesini kullanın.')
        return aid

    def add_folder(self):
        if self.busy():
            return
        folder=QFileDialog.getExistingDirectory(self,'WhatsApp veya başka bir fotoğraf klasörü seçin')
        if not folder:
            return
        root=Path(folder).resolve()
        matching=next((a for a in database.list_archives() if a[2]=='local' and Path(a[3]).resolve()==root),None)
        aid=matching[0] if matching else database.add_archive(root.name or 'Fotoğraf klasörü','local',str(root))
        def action(cancel,progress):
            from .scanner import scan_archive
            progress('Klasör taranıyor; orijinal fotoğraflar taşınmıyor…')
            scan_archive(aid,str(root),lambda n:progress(f'Taranan: {n}'),cancel)
            if cancel.is_set():
                return {'analyzed':0,'cached':0,'failed':0,'cancelled':True,'archive_id':aid}
            result=face_ui.analyze_contents(aid,cancel,progress)
            result['archive_id']=aid
            return result
        self.start_job(action,self.folder_analyzed,kind="analysis")

    def folder_analyzed(self,result):
        getattr(self.owner,'archive_status',{}).pop(result['archive_id'],None)
        self.owner.refresh_sources()
        self.scope.blockSignals(True)
        self.scope.clear()
        self.scope.addItem('Tüm arşivler',None)
        for aid,name,kind,location in getattr(self.owner,'work_archives',self.owner.archives):
            self.scope.addItem(name,aid)
        self.scope.setCurrentIndex(max(0,self.scope.findData(result['archive_id'])))
        self.scope.blockSignals(False)
        self.analyzed(result)

    def assign_selected(self):
        rows=self.selected_items()
        if not rows:
            QMessageBox.information(self,'Grubu değiştir','Önce ilgili fotoğrafları seçin.')
            return
        engine.assign_group(rows,self.destination.currentData())
        self.reload()

    def approve_selected_items(self):
        if self.busy():
            return
        rows=self.selected_items()
        if not rows:
            QMessageBox.information(self,'Önerileri onayla','Önce onaylamak istediğiniz fotoğrafları seçin.')
            return
        if not self.confirm('Seçilenleri onayla',
                            f'{len(rows)} fotoğrafın mevcut kategori önerisi onaylanacak. Dosyalar taşınmayacak.',
                            'Onayla'):
            return
        for row in rows:
            approved=copy.deepcopy(row)
            approved['reviewed']=True
            engine.save_item(approved)
        self.reload()
        self.status.setText(f'{len(rows)} öneri onaylandı; dosyalar yerinde kaldı.')

    def approve_group(self):
        if self.busy() or not self.members:
            return
        if not self.confirm('Grubu onayla',
                            f'{len(self.members)} fotoğrafın kategori kararını onaylamak istiyor musunuz? '
                            'Fotoğraflar taşınmayacak veya silinmeyecek.',
                            'Grubu Onayla'):
            return
        for row in self.members:
            row=copy.deepcopy(row)
            row['reviewed']=True
            engine.save_item(row)
        self.reload()
        self.status.setText('Bu grubun kategori kararları onaylandı. Dosyalar taşınmadı.')

    def file_group(self):
        if not self.members:
            return
        uids={r['uid'] for r in self.members}
        scope=self.scope.currentData()
        self.owner.nav_buttons['Tasnif'].click()
        page=self.owner.sorting_page
        page.scope.setCurrentIndex(max(0,page.scope.findData(scope)))
        def action(cancel,progress):
            plan=engine.sorting.build_plan(scope)
            plan['rows']=[r for r in plan['rows'] if r['uid'] in uids]
            return plan
        page.start_job(action,page.plan_ready)

    def trash_group(self,checked=False,selected_only=False):
        if self.busy():
            return
        rows=self.selected_items() if selected_only else self.members
        plan=engine.trash_plan(rows,self.group)
        plan['allow_local_quarantine']=True
        plan['prefer_local_quarantine']=True
        if not plan['rows']:
            return
        names=Counter(r['payload']['archive_name'] for r in plan['rows'])
        text=f"{engine.GROUPS[self.group]} grubundan {len(plan['rows'])} fotoğraf çöp kutusuna taşınacak.\n\n"+'\n'.join(f'{name}: {count} dosya' for name,count in names.items())
        if plan['other_groups']:
            text+='\n\nAynı dosyalar şu gruplardan da kaybolacak:\n'+'\n'.join(f'{engine.GROUPS[key]}: {count}' for key,count in plan['other_groups'].items())
        text+='\n\nÖnizlemeleri kontrol edin. Kalıcı silme kullanılmaz. Yerel dosyalar hızlı işlem için doğrudan aynı arşivdeki Mizansen Çöp Kutusu klasörüne taşınır; uygulamadan geri alınabilir. Drive dosyaları Drive çöp kutusuna gider.'
        if not self.confirm('Grubu sil — çöp kutusuna taşı',text,'Çöp Kutusuna Taşı'):
            return
        self.start_job(lambda cancel,progress:engine.trash_group(plan,cancel,progress),self.trashed)

    def trashed(self,result):
        self.last_journal=result['journal']
        self.reload()
        self.owner.source_changed()
        self.status.setText(f"Çöp kutusuna taşınan: {result['trashed']} · Hata: {result['failed']} · Kayıt: {result['journal']}")
        if result['errors']:
            QMessageBox.warning(self,'Çöp kutusu sonucu','\n'.join(result['errors'][:10])+'\n\nSonucu belirsiz işlemler için Çöp İşlemlerini Güncelle düğmesini kullanın.')

    def reconciled(self,result):
        self.reload()
        self.owner.source_changed()
        self.status.setText('Çöp kutusu işlem durumları güncellendi.')

    def open_trash(self):
        choice,ok=tr_dialogs.get_item(self,'Çöp kutusu','Açılacak çöp kutusu:',['Mizansen Yerel Çöp Kutusu','Windows Geri Dönüşüm Kutusu','Google Drive Çöp Kutusu'],0,False)
        if ok:
            if choice.startswith('Windows'):
                os.startfile('shell:RecycleBinFolder')
            elif choice.startswith('Google'):
                QDesktopServices.openUrl(QUrl('https://drive.google.com/drive/u/0/trash'))
            else:
                roots=[a for a in database.list_archives() if a[2]=='local' and (Path(a[3])/engine.LOCAL_TRASH).is_dir()]
                if not roots:
                    QMessageBox.information(self,'Çöp kutusu','Henüz bir Mizansen yerel çöp kutusu oluşturulmadı.')
                    return
                name,selected=tr_dialogs.get_item(self,'Arşiv seç','Çöp kutusu açılacak arşiv:',[a[1] for a in roots],0,False)
                if selected:
                    archive=next(a for a in roots if a[1]==name)
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(archive[3])/engine.LOCAL_TRASH)))

    def restore_trash(self):
        if self.busy():
            return
        path,_=QFileDialog.getOpenFileName(self,'Geri alınacak silme kaydı',self.last_journal or str(engine.REPORTS),'Çöp kutusu kaydı (*.jsonl)')
        if not path:
            return
        try:
            events=engine.sorting.read_journal(path)
            uids={r['item']['uid'] for r in events if r.get('type')=='intent'}
            restored={r['uid'] for r in events if r.get('type')=='restored'}
            count=len(uids-restored)
            if not count:
                raise ValueError('Bu kayıtta geri alınacak silme işlemi yok.')
        except (OSError,ValueError,KeyError) as exc:
            self.failed(str(exc))
            return
        if not self.confirm('Silme işlemini geri al',f'{count} fotoğraf için geri yükleme denenecek. Dolu hedeflerin üzerine yazılmaz. Mizansen yerel çöp kutusu ve Drive desteklenir; Windows sistem çöp kutusundaki dosyalar oradan geri yüklenir.','Geri Yükle'):
            return
        self.start_job(lambda cancel,progress:engine.restore_run(path,cancel,progress),self.restored)

    def restored(self,result):
        self.reload()
        self.owner.source_changed()
        self.status.setText(f"Geri yüklenen: {result['restored']} · Hata: {result['failed']}")
        if result['errors']:
            QMessageBox.warning(self,'Geri yükleme sonucu','\n'.join(result['errors'][:10]))


def ensure_content_page(window):
    """Create the processing page without switching away from the overview."""
    page = getattr(window, 'content_page', None)
    if page is None:
        window.content_page = ContentPage(window)
        window.content_page_index = window.pages.addWidget(window.content_page)
    return window.content_page


def install_content(window):
    button=QPushButton('🧠  Akıllı Gruplar')
    button.setObjectName('NavButton')
    button.setProperty('active',False)
    sidebar=window.nav_buttons['Tasnif'].parentWidget()
    sidebar.layout().insertWidget(sidebar.layout().indexOf(window.nav_buttons['Tasnif']),button)
    window.nav_buttons['Icerik']=button
    def open_page():
        window.album_mode=None
        window.selected_album=None
        existing = getattr(window, 'content_page', None)
        ensure_content_page(window)
        if existing is not None:
            window.content_page.reload()
        window.pages.setCurrentIndex(window.content_page_index)
        window.set_active_nav('Icerik')
    button.clicked.connect(open_page)
