# ChessLab Vision

[İngilizce ana sayfa](../README.md) · [Kısa tanıtım](walkthrough.mp4) · [130 maçlık rapor](../benchmarks/ultra-130/README.md)

## Kurulum

Apple Silicon işlemcili Mac, Xcode Komut Satırı Araçları ve Homebrew gerekir. Depoyu indirdikten sonra proje klasöründe `bash install.sh` çalıştır. Betik Python 3.11 ortamını kurar, eksikse OpenSSL ve Stockfish’i yükler, uygulamayı derleyip kullanıcı klasöründeki Applications dizinine kopyalar. Açmak için `open "$HOME/Applications/ChessLab Vision.app"` komutunu kullanabilirsin.

Tahta okuma için ChessQ Lite v4 modelini ayrıca sağlamalısın. Uygulama önce `~/Library/Application Support/ChessLabVision/chessq-lite-v4.safetensors` dosyasına, sonra En Croissant uygulamasının vision klasörüne bakar. Modelin ticari olmayan kullanım koşullarını ve [bağımlılık bilgilerini](../THIRD_PARTY.md) incele. Model yoksa motor karşılaşmaları yine çalışır.

## Dil seçimi

Panelin veya Elo penceresinin sağ üstündeki **TR / EN** menüsünden dil seç. İki pencere birlikte güncellenir. Seçim sonraki açılışlarda korunur. İlk açılışta macOS’un tercih edilen dili Türkçeyse panel Türkçe, diğer durumlarda İngilizce açılır.

## Projede yolunu bul

- [src/macos](../src/macos) içinde ekran seçimi, izinler, saat, fare ve motor bağlantısı bulunur.
- [src/ui](../src/ui) paneli ve Elo ekranını içerir. İngilizce metinler [en.js](../src/ui/en.js) dosyasındadır.
- [src/python](../src/python) tahta görüntülerini okur, turnuvaları çalıştırır ve sonuçları hesaplar.
- [tests](../tests) klasöründeki testler aynı ayrıma göre düzenlendi. [scripts](../scripts) kurulum ve doğrulama araçlarını içerir.
- [Kod rehberi](../src/README.md) ekran görüntüsünün nasıl hamle önerisine dönüştüğünü adım adım gösterir.

## İlk kullanım

Uygulama seçtiğin bölgeyi Mac’te inceler. İlk açılışta yalnızca hamle önerir. Otomatik oynatmayı kendi oyununda veya motor kullanımına açıkça izin verilen ortamlarda kullan.

1. Oyunu ve paneli yan yana aç. Tahtayı seç düğmesine bas. Tahtanın dıştaki iki karşı köşesi arasında sürükle. Çerçeve ve saatleri dışarıda bırak. Esc seçimi iptal eder. Tahta taşınırsa yeniden seç.
2. macOS bir paylaşım seçicisi açarsa tahtanın olduğu ekranı seçip paylaş. Panel, görüntüyü seçilen dikdörtgene kırpar. Duraklat, oturum paylaşımını da sonlandırır. Bu durumda Devam et ile ekranı tekrar seçebilirsin.
3. İlk konum oyun ortasındaysa hamle sırasını kontrol et. Görüntüden önceki rok ve geçerken alma hakları kesin çıkarılamaz. Bilinmeyen haklar kapalı kabul edilir. İzleme başlangıç konumunda başlarsa panel kuralları takip eder. İkiden fazla hamle kaçırılırsa sırayı yeniden kontrol et.
4. Duraklat düğmesi görüntü okumayı durdurur. Görüntüler varsayılan modda diske yazılmaz ve bir sunucuya gönderilmez.

## Otomatik oynatma

UCI modunda, tahtayı seçtikten sonra hamle sırasını ve beyazın hangi tarafta olduğunu kontrol et. Otomatik oynanacak taraf menüsünden Beyaz veya Siyah seç. Tahtanın altında hangi rengin olduğunu ayrıca belirt. Tıklama veya sürükleme yöntemini seçip otomatik oynat düğmesine bas. Mac ekran kaydı ve Erişilebilirlik izinlerini isterse ChessLab Vision için ver ve gerekirse yeniden aç. Tahta oyunun penceresinde bütünüyle görünür olmalı. Fareyi panel kullanacağından araya girmeden izle. Durdur düğmesi veya Esc otomatik oyunu kapatır. Duraklat düğmesi ayrıca görüntü okumayı durdurur.

Panel yalnızca seçilen rengin sırası geldiğinde hareket eder. Oyun penceresi taşınırsa alanı yeniden seç. Hamle uygulanamazsa otomatik tekrar denenmez. Terfi hamlelerini elle yap. İlk konum veya sıra yanlış tanınmışsa otomatik oynamayı başlatma.

## Hız ve motor gücü

| Mod | Normal analiz aralığı |
|---|---|
| Ultra | 80–160 ms |
| 1+0 Bullet | 160–400 ms |
| Blitz | 400–1.500 ms |
| Standart | 0,5–1,3 sn |
| Derin | 2–5 sn |
| Maksimum | 5–15 sn |

Başlangıçta hızlı, şah veya kritik taş alma durumlarında daha uzun analiz yapılır. Tek yasal hamle varsa motor araması atlanır. Bu süreler motor bütçesidir. Ekran okuması ve tıklamalar ayrıca zaman alır. Süre kontrolünü oyun içinde ayrıca seç.

Kendi rengini ve tahtayı seçtikten sonra **Saat seç** düğmesine basarak aynı ekrandaki kendi sürenin sadece rakamlarını çerçevele. Panelde süreyi kontrol et. Saat okuması isteğe bağlıdır. Panel süre azaldığında motor bütçesini kısaltır, son 15 saniyede ek beklemeyi kapatır ve son 4 saniyede aramayı 45 ms ile sınırlar. Saat okunamazsa normal moda geri dönülür. × saati kaldırır. Saat değişikliklerini otomatik takip etmek için pencere görünür kalmalı.

Ponder açıkken panel kendi hamlesini doğruladıktan sonra Stockfish’in tahmin ettiği rakip yanıtına karşı aramayı başlatır. Rakip başka bir hamle yaparsa o aramanın sonucu atılır. İşlemci kullanımını sınırlamak için rakibin sırasında ön analiz hızlı modlarda 5, diğerlerinde 15 saniye ile sınırlıdır. Motor, ilk doğrulanmış konumdan itibaren izlenebilen hamle geçmişini alır.

Tehdit anahtarı hesaplamayı ve beklemeyi birlikte kapatır. Ultra, Bullet ve Blitz modlarında puanlar açılsa bile ek bekleme uygulanmaz. Tercihler mod başına saklanır. Mod veya tehdit ayarı değişirse otomatik oyun durur. Sırayı kontrol edip tekrar başlat.

Varsayılan Stockfish en yüksek beceri düzeyinde, Elo sınırı kapalı, MultiPV 1, 1 GB önbellek ve en fazla 10 iş parçacığı ile çalışır. İsteğe bağlı Syzygy tablolarını indirmek için kurulumdan sonra proje klasöründe `"$HOME/Library/Application Support/ChessLabVision/runtime/bin/python" scripts/installtables.py` çalıştır. TB göstergesi aramada bir tablo eşleşmesi olduğunu belirtir. Harici motorların kendi güç ayarları korunur.

## Tehdit puanı ve ek süre

Tüm hamleler düğmesi, sırası gelen tarafın yasal hamlelerini tehdit puanına göre sıralar. Her hamlenin altında puana en çok katkıda bulunan iki etken gösterilir. Puan 0 ile 100 arasında yerel bir tahmindir. Şah ve mat, terfi, taş alma, yeni saldırılar ve rakibin bir sonraki hamlede yaratabileceği tehlikeler hesaba katılır. Yüksek puan riskli bir hamleyi de gösterebilir. En iyi hamleyi bağlı UCI motoru belirler.

| Puan | Derece | Otomatik oyunda ek süre |
|---|---|---|
| 0–29 | Düşük | Yok |
| 30–59 | Orta | Yok |
| 60–74 | Yüksek | 1,5 sn |
| 75–89 | Çok yüksek | 3 sn |
| 90–100 | Kritik | 5 sn |

Geri sayım, motor hamleyi seçtikten sonra başlar. Kısa süreli modlarda ve saatte 15 saniyeden az kaldığında bekleme uygulanmaz. Ekrandaki konum değişirse veya okunamazsa geri sayım iptal olur. Esc ve Durdur düğmesi bekleyen hamleyi de iptal eder. Terfi hamleleri elle yapılır.

## Motor bağlantısı

Uygulama Stockfish’i önce destek klasöründe, ardından En Croissant motorları arasında ve Homebrew dizininde arar. **Motoru bağla** ile seçilen program senin kullanıcı yetkilerinle çalışır. Yalnızca güvendiğin Python betiklerini ve macOS motorlarını aç.

- UCI modunda panel konumu FEN olarak motora iletir. Motorun uci, isready, position fen, go movetime ve stop komutlarını desteklemesi gerekir.
- Bağımsız modda panelin kendi ekran okuması kapanır. Seçtiğin motor ekranı kendisi okur, standart çıktıya e2e4 veya bestmove e2e4 gibi bir satır yazar. Motorun kendi izinleri ve bağımlılıkları gerekebilir.

## Erişilebilirlik

Erişilebilirlik kapalıysa **Ayarları aç** düğmesine bas. Kullanıcı klasöründeki Applications dizininden ChessLab Vision uygulamasını seç. İzin göstergesi yeşile döndüğünde otomatik oynatmayı başlatabilirsin.

Güncellemelerde aynı yerel imzayı kullanmak için bu Mac’te ~/Library/Application Support/ChessLabVision/Signing klasörünü koru. Bu klasörde özel imza anahtarı bulunur. Paylaşma veya proje paketine ekleme. Sistem güven deposu değiştirilmez.

Güncellerken açık testleri duraklat, uygulamayı kapat ve yeni sürümün klasöründe `bash install.sh` komutunu tekrar çalıştır.

## Elo testi

Panelden **Elo testi** düğmesini aç. Daha önce test yaptıysan kayıt listesinden seçebilirsin. Üstteki **Duraklat** ve **Devam et** düğmeleri tamamlanan maçları korur. Yarım kalan tek maç aynı açılış ve renkle yeniden başlar. Yerel arka plan süreci panel kapatıldığında sürer. Oturum kapandıktan veya bilgisayar yeniden başlatıldıktan sonra gerekirse seriyi listeden seçip devam ettir. Test yüksek işlemci gücü kullanır. Aynı anda canlı otomatik oyun çalıştırmak ölçümü etkileyebilir.

Yeni bir seride motor veya görüntü testi, mod, rakip ve maç sayısını seç. Uzun testler ikinci tıklamayla başlar. Motor testi, panelin yerleşik Stockfish ayarını kullanır. İçe aktarılan harici motorlar bu teste katılmaz. İki süreç de en fazla 10 iş parçacığı, 1024 MB önbellek ve varsa Syzygy tablolarıyla çalışır. Ponder kapalıdır. Ultra hamle başına 80, 100 veya 160 ms kullanır. Tek yasal hamle varsa arama yapılmaz. Motor testinde toplam oyun saati yoktur. Görüntü simülasyonu gerçek ChessQ Lite ile örnek tahtayı doğrular, tıklama sürelerini benzetir ve iki tarafa ayrı saat uygular. Gerçek ekranı ve fareyi kullanmaz. Doğrulanamayan görüntü testi durdurur ve o oyun puana katılmaz.

Tam seri her mod için 700 maç içerir. Stockfish rakibinin 2000 ve 2400 ayarlarında 50’şer, 2800 ve 3000 ayarlarında 100’er, 3190 ve sınırsız güçte 200’er maç oynanır. Aynı açılış iki renkle denenir. Mat, pat ve diğer oyun sonlarının yanında üçlü tekrar, 50 hamle ve açılıştan sonra 400 yarım hamle sınırı beraberlik sayılır. Beş veya daha az taşta yarım hamle sayacı sıfırsa uygun konumlar Syzygy ile sonuçlandırılabilir.

Yerel performans tahmini sadece dereceli rakiplerle tamamlanan renk çiftlerinden hesaplanır. Galibiyet bir, beraberlik yarım puandır. En yüksek referans 3190 olduğundan daha yüksek tahminler modelin gözlenen aralık dışına uzatılmasıdır. %95 aralık çiftlerin bağımsız olduğunu varsayar. Açılışların benzerliğini ve rakip ayarlarının kalibrasyon hatasını kapsamaz. FIDE veya çevrimiçi platform derecesi olarak kullanma.

**Klasörü aç** ile her maçtan sonra yenilenen Türkçe Rapor.md, İngilizce Report.md, results.csv ve matches.pgn dosyalarına ulaşabilirsin. Tüm kayıtlar `~/Library/Application Support/ChessLabVision/Turnuvalar` içinde bulunur. Arşivdeki 130 maçlık örnek seri ayrı bir [rapor](../benchmarks/ultra-130/README.md) olarak sunulur.
