# Eski Veresiye dosyalarından çıkarılan yapı

## Veritabanları

- Data.edb içinde Firma ve Setting tabloları var. Firma tablosu dönem, işletme bilgileri ve para birimini tutuyor. Setting tablosu sorgu/arama/hesap/filtre tercihleri, tema, otomatik tamamlama, SMTP sunucusu ve yedekleme tarih/yolu gibi alanları tutuyor. Parolalar ve kişisel e-posta bilgileri yeni uygulamaya aktarılmıyor.
- Frm1.edb içinde CariKart, Data ve ATemp tabloları var. CariKart müşteri kartlarını; Data borç/alacak hareketlerini; ATemp hareket türüne göre açıklama önerilerini tutuyor.
- İncelenen eski veride 13 cari kartı, 565 hareket ve 422 açıklama önerisi bulunuyor. Hareket türleri Borç Dekontu, Tahsilat ve Alacak Dekontu.
- .exa yedekleri başlıkta EXABilişim yedeği olduğunu belirtiyor. İlk sürüm eski özel yedek biçimini geri yüklemez; yalnızca CariDefter SQLite yedeğini kullanır.

## Menü ve iş akışı ipuçları

Veritabanlarında menü tanımı veya ekran yerleşimi tablosu bulunmuyor. Menü bilgisi sürüm notu Benioku.rtf ve kullanıcının ekran görüntülerinden çıkarıldı.

- Firmalar: firma/dönem seçimi, firma hesapları, yıl sonu devir işlemleri
- İşlemler: cari hareketleri (F3)
- Yedek: yedek al ve geri yükle (F4)
- Araçlar: açıklamalar, parola değişimi, e-posta ayarları ve genel ayarlar
- Yardım: yardım, hakkında (F1), üretici sitesi
- Cari kartı: tarih, kod, ünvan, yetkili, GSM/telefon/faks, adres, il/ilçe, vergi, e-posta, web, limit, hesap durumu ve özel not
- Hareket: tarih/saat, tür, açıklama, borç/alacak ve cari
- Genel sorgu: ad/yetkili ile arama, sıralama ve tarih aralığı/filtre
- Diğer sürüm notları: veresiye listesi hazırlama, Excel aktarımı, hesabı sıfırlama/kapatma, açıklama otomatik tamamlama, istatistik, tema, bakım ve yedekleme

## Yeni uygulamanın veri modeli

CariDefter.sqlite3, eski veritabanı dosyalarından ayrıdır. İlk içe aktarma eski .edb dosyalarını SQLite salt okunur modda açar. Eski kimlikler, tutarlar (kuruş cinsinden) ve metin alanları korunur. Yeni hareketler yalnızca CariDefter veritabanına kaydedilir.

Yıl sonu devir işleminin hangi kayıtları yeni döneme kopyaladığı ve eski dönemi nasıl kapattığı dosyalardan doğrulanamadı. Bu nedenle CariDefter ilk sürümünde sadece devir önizlemesi sunar, muhasebe kayıtlarına sessizce müdahale etmez.



## CariDefter için sadeleştirilmiş işlem dili

Kullanıcının iş akışı iki işlemdir: **İş Ekle** alacağı artırır; **Tahsilat** alınan ödemeyi düşer. Yeni arayüzde Borç Dekontu ve Alacak Dekontu seçenekleri yoktur. Tahsilat tutarı cari hesabın kalan alacağını aşamaz.
