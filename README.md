# CariDefter

CariDefter, eski Veresiye programındaki cari kartı ve hareket takibini temel alan yeni, yerel çalışan masaüstü uygulamasıdır. Uygulama Python 3 ve Windows Tkinter ile hazırlanmıştır; ek paket kurmak gerekmez.

## Başlatma

Windows'ta CariDefter.exe dosyasına çift tıklayın. Python kurulu olmasına gerek yoktur.

## Veri güvenliği ve içe aktarma

İlk açılışta uygulama C:\TERKON\Veresiye\Data\Data.edb ve Frm1.edb dosyalarını salt okunur açar ve cari kartları, hareketleri, açıklama önerilerini ve bazı arayüz tercihlerini yeni CariDefter.sqlite3 dosyasına aktarır. Eski dosyalar değiştirilmez. Yeni kayıtlar yalnızca bu klasördeki yeni SQLite veritabanına yazılır.

Yedeği menüdeki Yedek > Yedek Al ile oluşturun. Yedekler Yedekler klasörüne alınabilir. Geri yükleme öncesinde mevcut veritabanının bir güvenlik kopyası otomatik oluşturulur.

## İlk sürümde bulunanlar

- Cari kartı ekleme, düzenleme, arama ve hesap durumunu değiştirme
- Cari ekstreleri ve iş toplamı/tahsilat/kalan alacak görünümü
- İş Ekle, Tahsilat, Borç Alma ve Borç Ödeme işlemlerini ekleme, düzenleme ve silme
- Tarih, işlem türü, cari ve açıklamaya göre hareket arama
- Aylık raporlar ve Excel'de açılabilen CSV dışa aktarımı
- Firma bilgileri, açıklama tamamlama listesi, yedekleme ve geri yükleme
- Yıl sonu devir bakiyeleri önizlemesi

Yıl sonu devrinin muhasebe kayıtlarını etkileyen kuralı eski dosyalarda kayıtlı olmadığı için ilk sürüm otomatik devir hareketi oluşturmaz; önizleme ekranı yalnızca bakiyeleri listeler.

