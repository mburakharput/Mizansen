"""One shared completion filter for the main, filing, and smart-group menus."""
from PySide6.QtCore import QObject,QTimer,QFileSystemWatcher
from PySide6.QtWidgets import QCheckBox,QPushButton,QHBoxLayout,QMessageBox
from . import database,archive_workflow
from .sorting_page import Job

class WorkflowControls(QObject):
    def __init__(self,window):
        super().__init__(window)
        self.window=window;self.worker=None;self.checks=[];self.finish_buttons=[];self.closing=False;self.pending=False
        window.archive_status={};window.show_completed=False
        for name in ('sorting_page','content_page'):
            page=getattr(window,name,None)
            if page is not None: self.attach_page(page)
        window.add_button.setText('İşlem İçin Klasör Aç')
        window.add_button.setToolTip('Tasnif veya akıllı gruplama için klasör açar. Ana arşiv listesine eklemez; fotoğraflar kaynakta kalır.')
        self.timer=QTimer(self);self.timer.setInterval(300000);self.timer.timeout.connect(self.refresh)
        self.watcher=QFileSystemWatcher(self)
        self.debounce=QTimer(self);self.debounce.setSingleShot(True);self.debounce.setInterval(1500)
        self.debounce.timeout.connect(self.refresh)
        self.watcher.directoryChanged.connect(lambda _:self.debounce.start())
        self.timer.start();QTimer.singleShot(0,self.refresh)

    def controls(self,selected):
        check=QCheckBox('Tamamlananları göster')
        check.setChecked(self.window.show_completed)
        check.setToolTip('Düzenlenen kaynaklar silinmez; bekleyen iş listesinden gizlenir.')
        check.toggled.connect(self.toggle);self.checks.append(check)
        finish=QPushButton('İşim Bitti')
        finish.setToolTip('Seçili klasörü bekleyenlerden kaldır. Yeni fotoğraf gelince tekrar görünür.')
        finish.clicked.connect(lambda:self.finish(selected()));self.finish_buttons.append(finish)
        return check,finish

    def attach_page(self,page):
        if getattr(page,'_workflow_attached',False): return
        page._workflow_attached=True
        row=QHBoxLayout();check,finish=self.controls(lambda:page.scope.currentData())
        row.addWidget(check);row.addWidget(finish);row.addStretch()
        page.layout().insertLayout(2,row)

    def busy(self):
        w=self.window
        return w.thread is not None or any(getattr(getattr(w,name,None),'worker',None) is not None for name in ('sorting_page','content_page'))

    def toggle(self,value):
        if self.busy():
            value=self.window.show_completed
        self.window.show_completed=value
        for check in self.checks:
            check.blockSignals(True);check.setChecked(value);check.blockSignals(False)
        if not self.busy(): self.window.refresh_sources()

    def start(self,action):
        self.worker=Job(action,self.window)
        self.worker.ready.connect(self.ready)
        self.worker.failed.connect(lambda text:self.window.info.setText('Klasör listesi kontrol edilemedi: '+text))
        self.worker.finished.connect(self.finished)
        for button in self.finish_buttons: button.setEnabled(False)
        self.worker.start()

    def refresh(self):
        if self.closing: return
        if self.worker or self.busy():
            self.pending=True
            self.debounce.start()
            return
        self.pending=False
        archives=database.list_archives()
        self.start(lambda cancel,progress:archive_workflow.inspect(archives,cancel))

    def ready(self,status):
        if self.closing or self.busy(): return
        w=self.window
        old={aid:row.get('done') for aid,row in w.archive_status.items()}
        new={aid:row.get('done') for aid,row in status.items()}
        w.archive_status=status
        directories=set()
        from pathlib import Path
        with database.connect() as db:
            directories.update(str(Path(row[0]).parent) for row in db.execute('SELECT path FROM media'))
        directories.update(str(a[3]) for a in database.list_archives() if a[2]=='local')
        current=set(self.watcher.directories())
        desired={p for p in directories if Path(p).is_dir()}
        if current-desired: self.watcher.removePaths(sorted(current-desired))
        if desired-current: self.watcher.addPaths(sorted(desired-current))
        if old!=new: w.refresh_sources()

    def finished(self):
        worker=self.worker;self.worker=None;worker.deleteLater()
        for button in self.finish_buttons: button.setEnabled(True)
        if self.closing: self.window.close()
        elif self.pending: QTimer.singleShot(0,self.refresh)

    def finish(self,aid):
        if self.worker or self.busy(): return
        archive=next((a for a in database.list_archives() if a[0]==aid),None)
        if archive is None:
            QMessageBox.information(self.window,'Klasör seçin','Önce tek bir kaynak klasör seçin.')
            return
        text=(f'{archive[1]} bekleyen klasörler listesinden gizlenecek.\n\n'
              'Bu düğme dosya taşımaz ve silmez. Klasörlemeyi henüz uygulamadıysanız dosyalar mevcut yerlerinde kalır. '
              'Kaynakta yeni fotoğraf geldiğinde klasör yeniden görünür. Google Drive için kaynak listesinin yenilenmesi gerekir.\n\n'
              'Kaydı Tamamlananları göster seçeneğiyle tekrar açabilirsiniz.')
        if QMessageBox.question(self.window,'Bu klasörle işiniz bitti mi?',text,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        def action(cancel,progress):
            archive_workflow.mark_finished(archive,cancel)
            return archive_workflow.inspect(database.list_archives(),cancel)
        self.start(action)

    def close(self,event):
        self.closing=True;self.timer.stop();self.debounce.stop()
        if self.worker:
            self.worker.cancel.set();event.ignore();return True
        return False

def install_workflow(window):
    window.workflow_controls=WorkflowControls(window)
    window.refresh_sources()

def request_refresh(window):
    controls=getattr(window,'workflow_controls',None)
    if controls: QTimer.singleShot(0,controls.refresh)

def sync_pages(window):
    for name in ('sorting_page','content_page'):
        page=getattr(window,name,None)
        if page is None: continue
        sources=getattr(window,'work_archives',window.archives)
        visible_ids=tuple(a[0] for a in sources)
        changed=getattr(page,'_workflow_visible_ids',None)!=visible_ids
        page._workflow_visible_ids=visible_ids
        previous=page.scope.currentData()
        page.scope.blockSignals(True);page.scope.clear()
        page.scope.addItem('Tüm klasörler' if window.show_completed else 'Bekleyen klasörler',None)
        for aid,label,kind,location in sources:
            suffix=' · Tamamlandı' if window.archive_status.get(aid,{}).get('done') else ''
            page.scope.addItem(label+suffix,aid)
        page.scope.setCurrentIndex(max(0,page.scope.findData(previous)))
        page.scope.blockSignals(False)
        if changed or previous!=page.scope.currentData():
            if name=='sorting_page': page.invalidate_plan()
            else: page.reload()
    from .guided_home import refresh_source_choices
    refresh_source_choices(window)
