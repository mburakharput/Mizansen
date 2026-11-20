"""Face enrollment UI; identities are always supplied by the archive owner."""
from collections import Counter
from PySide6.QtWidgets import QMessageBox,QInputDialog,QFileDialog
from . import faces

def manage(page):
    if page.busy(): return
    archive=page.scope.currentData()
    if archive is None:
        QMessageBox.information(page,'Kişileri tanıt','Önce üstteki listeden tek bir arşiv seçin. Kişi kayıtları her arşiv için ayrıdır.')
        return
    counts=Counter((r['person'],r['role']) for r in faces.profiles(archive))
    status='\n'.join(f"{faces.ROLES[role] if person in ('self','spouse') else person}: {count} örnek" for (person,role),count in counts.items()) or 'Henüz kişi tanıtılmadı.'
    choices=list(faces.ROLES.values())+['Kişi Örneklerini Denetle', 'Kişi Adını Değiştir', 'Kişi Kaydını Sil']
    choice,ok=QInputDialog.getItem(page,'Kişileri tanıt',status+'\n\nHer örnekte yalnızca bir kişinin yüzü net görünmeli.\nHer kişi için farklı açılardan 3–5 örnek önerilir.\nEkleyeceğiniz kişi:',choices,0,False)
    if not ok: return
    if choice=='Kişi Örneklerini Denetle':
        from .face_sample_audit import audit_face_samples
        report=audit_face_samples(faces.profiles(archive), archive=archive)
        summary=(f"{report['people']} kişi · {report['samples']} yüz örneği · "
                 f"{report['invalid_samples']} geçersiz örnek · "
                 f"{len(report['warnings'])} inceleme uyarısı")
        descriptions=[]
        for warning in report['warnings'][:20]:
            if warning['issue']=='inconsistent_same_person':
                descriptions.append(f"• {warning['person_a']}: tutarsız örnekler")
            else:
                descriptions.append(f"• {warning['person_a']} / {warning['person_b']}: "
                                    "farklı kişilere çok benzer örnekler")
        if len(report['warnings'])>20:
            descriptions.append('• Daha fazla uyarı mevcut.')
        note=("Bu yalnızca inceleme önerisidir. Yüzler birleştirilmez, "
              "kimlikler değiştirilmez. İlgili örnekleri kişi kayıtlarında "
              "kontrol edin.")
        QMessageBox.information(page, 'Kişi örnekleri denetimi',
                                summary+'\n\n'+('\n'.join(descriptions)+'\n\n'
                                if descriptions else '')+note)
        return
    if choice=='Kişi Adını Değiştir':
        people=list(dict.fromkeys(r['person'] for r in faces.profiles(archive)
                                  if r['role'] in ('family','friends')))
        if not people:
            QMessageBox.information(page,'Kişi adını değiştir','Adı değiştirilebilecek aile veya arkadaş kaydı yok.')
            return
        person,ok=QInputDialog.getItem(page,'Kişi adını değiştir',
                                       'Adını değiştireceğiniz kişiyi seçin:',people,0,False)
        if not ok: return
        default=person.partition(':')[2]
        new_name,ok=QInputDialog.getText(page,'Kişi adını değiştir','Yeni kişi adı:',text=default)
        if not ok: return
        if QMessageBox.question(page,'Kişi adını değiştir',
                'Yalnızca bu arşivdeki yüz referansı adı değiştirilecek.\\n'
                'Onaylanmış fotoğraf grupları korunacak. Devam edilsin mi?',
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
            return
        try:
            changed=faces.rename_person(archive,person,new_name)
        except (ValueError,OSError) as error:
            QMessageBox.warning(page,'Kişi adı değiştirilemedi',str(error))
            return
        page.status.setText(f'{changed} yüz örneğinin kişi adı güncellendi. Yüzleri Eşleştir ile önerileri yenileyin.')
        return
    if choice==choices[-1]:
        if not counts: return
        people=list(dict.fromkeys(r['person'] for r in faces.profiles(archive)))
        person,ok=QInputDialog.getItem(page,'Kişi kaydını sil','Silinecek kişi (fotoğraflar silinmez):',people,0,False)
        if ok and QMessageBox.question(page,'Kişi kaydını sil','Bu kişinin yüz örnekleri silinsin mi? Onayladığınız gruplar korunur.',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            faces.forget(archive,person)
            page.status.setText('Kişi kaydı silindi. Otomatik önerileri güncellemek için Yüzleri Eşleştir düğmesine basın.')
        return
    role=list(faces.ROLES)[choices.index(choice)]
    person=role
    if role in ('family','friends'):
        person,ok=QInputDialog.getText(page,'Kişiye isim ver','Bu kişiye vereceğiniz isim (ör. Anne veya Ayşe):')
        if not ok or not person.strip(): return
        person=role+':'+person.strip()
    paths,_=QFileDialog.getOpenFileNames(page,'Bu kişinin tek başına ve net göründüğü örnekleri seçin','','Fotoğraflar (*.jpg *.jpeg *.png *.webp *.bmp);;Tüm dosyalar (*)')
    if not paths: return
    def ready(result):
        page.status.setText(f"{result['added']} yüz örneği eklendi. Yüzleri Eşleştir ile mevcut fotoğrafları gruplayın.")
        if result['errors']: QMessageBox.warning(page,'Eklenemeyen örnekler','\n'.join(result['errors'][:12]))
    page.start_job(lambda cancel,progress:faces.enroll(archive,person,role,paths,cancel,progress),ready)

def identify(page):
    def ready(result):
        page.reload()
        page.status.setText(f"Yüz işlemi: {result['matched']} · Seri önerisi: {result.get('series',0)} · Eşleşme yapılmayan: {result['skipped']} · Hata: {len(result['errors'])}"+(' · Durduruldu.' if result['cancelled'] else ' · Önerileri inceleyip grubu onaylayabilirsiniz.'))
        if result['errors']: QMessageBox.warning(page,'Yüz eşleştirme','\n'.join(result['errors'][:12]))
    if not any(faces.profiles(a[0]) for a in getattr(page.owner,'work_archives',page.owner.archives) if page.scope.currentData() in (None,a[0])):
        QMessageBox.information(page,'Önce kişileri tanıtın','Kişileri Tanıt düğmesiyle eşinizin ve sizin örnek fotoğraflarınızı ekleyin. Aile ve arkadaşlarınızı da ayrı ayrı tanıtabilirsiniz.')
        return
    scope=page.scope.currentData();allowed={a[0] for a in getattr(page.owner,'work_archives',page.owner.archives)}
    page.start_job(lambda cancel,progress:faces.identify(scope,cancel,progress,archive_ids=allowed),ready)

def analyze_contents(archive,cancel,progress,archive_ids=None):
    from . import content_engine
    result=content_engine.analyze(archive,cancel,progress,archive_ids=archive_ids)
    if not cancel.is_set(): result['faces']=faces.identify(archive,cancel,progress,archive_ids=archive_ids)
    return result
