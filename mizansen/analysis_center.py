"""Background, read-only review of indexed photo previews."""
import threading
from pathlib import Path
from PySide6.QtCore import Qt, QObject, QThread, Signal, Slot
from PySide6.QtWidgets import QComboBox,QDialog,QHBoxLayout,QLabel,QLineEdit,QListWidget,QMessageBox,QPushButton,QVBoxLayout

class AnalysisWorker(QObject):
    completed=Signal(list)
    failed=Signal(str)

    def __init__(self,rows,mode,query,stop):
        super().__init__()
        self.rows=rows
        self.mode=mode
        self.query=query
        self.stop=stop

    @Slot()
    def run(self):
        try:
            from .semantic_search import search_indexed_photos
            from .duplicate_analysis import compare_previews
            from .quality_analysis import rank_review_candidates
            from .memory_suggestions import suggest_memories
            from .archive_health import audit_indexed_items
            def read_preview(row):
                path=Path(row.get('thumbnail') or '')
                try:
                    return path.read_bytes() if path.is_file() else None
                except OSError:
                    return None
            if self.mode==0:
                ranked=search_indexed_photos(self.rows,self.query,cancelled=self.stop)
                lines=[f"{score:.3f} · {(row.get('payload') or {}).get('name',row.get('uid'))}" for score,row in ranked]
            elif self.mode==1:
                pairs=compare_previews(self.rows,read_preview,cancelled=self.stop)
                names={str(row['uid']):(row.get('payload') or {}).get('name',row['uid']) for row in self.rows}
                lines=[f"{names.get(a,a)} ↔ {names.get(b,b)} · "+('Aynı önizleme' if kind=='exact' else f'Görsel benzer (mesafe: {distance})')
                       for a,b,kind,distance in pairs]
            elif self.mode==2:
                ranked=rank_review_candidates(self.rows,read_preview,cancelled=self.stop)
                lines=[f"{(row.get('payload') or {}).get('name',row['uid'])} · "+', '.join(metrics['flags'])
                       for row,metrics in ranked if metrics['flags']]
            elif self.mode==3:
                memories=suggest_memories(self.rows,cancelled=self.stop)
                lines=[f"{m['date']} · {m['label']} · {m['count']} fotoğraf (sanal öneri)" for m in memories]
            else:
                audit=audit_indexed_items(self.rows,cancelled=self.stop)
                labels={'missing_uid':'Eksik kayıt kimliği',
                        'missing_archive_id':'Eksik arşiv kimliği',
                        'missing_name':'Eksik dosya adı',
                        'missing_capture_date':'Çekim tarihi yok',
                        'missing_preview_cache':'Önizleme önbelleği eksik'}
                lines=[f"{entry['name'] or '(adsız kayıt)'} · "+', '.join(labels.get(issue,issue) for issue in entry['issues'])
                       for entry in audit['warnings']]
                lines.insert(0,f"Sağlık özeti: {audit['checked']} etkin katalog kaydı · {len(audit['warnings'])} uyarılı kayıt. "
                               "Eksik önizleme orijinal dosyanın kayıp olduğunu göstermez.")
            self.completed.emit(lines)
        except Exception as error:
            self.failed.emit('Analiz tamamlanamadı: '+str(error))

class AnalysisCenter(QDialog):
    def __init__(self,parent=None,archive_id=None):
        super().__init__(parent)
        self.setWindowTitle('Mizansen · Akıllı İnceleme')
        self.resize(760,560)
        self.archive_id=archive_id
        self.thread=None
        self.worker=None
        self.stop_event=None
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel('Yalnızca indekslenmiş önizlemeler incelenir. Fotoğraflar değiştirilmez.'))
        filters=QHBoxLayout()
        self.mode=QComboBox()
        self.mode.addItems(['Görsel arama (CLIP)','Benzer fotoğraflar','Kalite uyarıları','Anı önerileri','Arşiv sağlığı'])
        filters.addWidget(self.mode)
        self.query=QLineEdit()
        self.query.setPlaceholderText('İngilizce görsel açıklama yazın…')
        filters.addWidget(self.query,1)
        layout.addLayout(filters)
        self.mode.currentIndexChanged.connect(lambda index:self.query.setEnabled(index==0))
        actions=QHBoxLayout()
        self.start=QPushButton('Analizi Başlat')
        self.start.clicked.connect(self.start_analysis)
        self.cancel=QPushButton('Durdur')
        self.cancel.setEnabled(False)
        self.cancel.clicked.connect(self.stop_analysis)
        actions.addWidget(self.start)
        actions.addWidget(self.cancel)
        layout.addLayout(actions)
        self.status=QLabel('Hazır · Otomatik silme/taşıma yapılmaz.')
        layout.addWidget(self.status)
        self.list=QListWidget()
        layout.addWidget(self.list,1)
        layout.addWidget(QLabel('Benzer önizleme, orijinal dosyanın aynı olduğunu kanıtlamaz.'))

    def start_analysis(self):
        if self.thread is not None:
            return
        if self.mode.currentIndex()==0 and not self.query.text().strip():
            QMessageBox.information(self,'Arama metni','Lütfen görüntüyü tarif edin.')
            return
        from .content_engine import all_items
        rows=[row for row in all_items() if self.archive_id in (None,'__all__')
              or (row.get('payload') or {}).get('archive_id')==self.archive_id]
        if not rows:
            self.status.setText('Bu arşivde indekslenmiş fotoğraf bulunamadı.')
            return
        self.list.clear()
        self.stop_event=threading.Event()
        self.thread=QThread(self)
        self.worker=AnalysisWorker(rows,self.mode.currentIndex(),self.query.text(),self.stop_event)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.completed.connect(self.on_results)
        self.worker.failed.connect(self.on_error)
        self.worker.completed.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.thread.finished.connect(self.finished)
        self.thread.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.start.setEnabled(False)
        self.cancel.setEnabled(True)
        self.mode.setEnabled(False)
        self.query.setEnabled(False)
        self.status.setText(f'{len(rows)} kayıt inceleniyor…')
        self.thread.start()

    def stop_analysis(self):
        if self.stop_event is not None:
            self.stop_event.set()
            self.cancel.setEnabled(False)
            self.status.setText('Durdurma isteği gönderildi…')

    @Slot(list)
    def on_results(self,lines):
        self.list.addItems(lines[:1000])
        cancelled=bool(self.stop_event and self.stop_event.is_set())
        self.status.setText(f"{'İptal edildi' if cancelled else 'Tamamlandı'} · {len(lines)} sonuç"+(' (ilk 1000)' if len(lines)>1000 else ''))

    @Slot(str)
    def on_error(self,message):
        self.status.setText(message)

    @Slot()
    def finished(self):
        self.thread=None
        self.worker=None
        self.stop_event=None
        self.start.setEnabled(True)
        self.cancel.setEnabled(False)
        self.mode.setEnabled(True)
        self.query.setEnabled(self.mode.currentIndex()==0)

    def closeEvent(self,event):
        if self.thread is not None:
            self.stop_analysis()
            event.ignore()
        else:
            super().closeEvent(event)
