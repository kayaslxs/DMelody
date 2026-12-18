# Melodika Bridge

Windows terminal uygulamasi. Melodikadan gelen tek sesli notayi algilar ve egitimde o notaya atanmis klavye tusunu nota duyuldugu surece basili tutar.

## Gereksinimler

- Windows 10/11, 64-bit
- Python 3.11 (64-bit) onerilir
- Mikrofon veya bilgisayara bagli ses girisi

## Kurulum

1. Bu klasoru bilgisayariniza cikartin.
2. `install.bat` dosyasini calistirin.
3. Ses giris aygitlarini gormek icin `devices.bat` dosyasini calistirin.

## Egitim

`train.bat` dosyasini calistirin.

- Melodikadan tek bir notayi calin ve sabit tutun.
- Terminal notayi algiladiginda atamak istediginiz klavye tusuna basin.
- Program eslestirmeyi `data/mappings.json` dosyasina kaydeder.
- Sonraki notaya gecmeden once onceki sesi kesin.
- Egitim sirasinda `ESC` ile cikabilirsiniz.

Komut satiri alternatifi:

```powershell
.\.venv\Scripts\python.exe main.py train
```

## Canli kullanim

`live.bat` dosyasini calistirin. Ardindan klavyeden girdi gondermek istediginiz uygulamayi one alin.

- Nota tanindiginda eslestirilmis tus basilir ve nota duyuldugu surece basili kalir.
- Nota degistiginde eski tus birakilir, yenisi basilir.
- Ses kesildiginde, son nota tespitinden sonra varsayilan 100 ms icinde tus birakilir. Bu bekleme, anlik algilama kayiplarinda tusun erken birakilmasini onler.
- Programdan `Ctrl+C` ile cikildiginda basili tus serbest birakilir.

Komut satiri alternatifi:

```powershell
.\.venv\Scripts\python.exe main.py live
```

Baska bir mikrofon kullanmak icin once `devices.bat` ile numarasini bulun, sonra:

```powershell
.\.venv\Scripts\python.exe main.py train --device 2
.\.venv\Scripts\python.exe main.py live --device 2
```

## Ayarlar

`config.json` temel gecikme ve algilama ayarlarini icerir:

- `sample_rate`: `0` ise mikrofonun varsayilan ornekleme hizi kullanilir.
- `hop_size`: Her analiz adiminda ilerlenen ornek sayisi. Varsayilan 256.
- `frame_size`: Nota tahmini icin kullanilan pencere. Varsayilan 2048.
- `min_frequency` / `max_frequency`: Algilanacak frekans araligi.
- `rms_threshold`: Ortam gurultusunu elemek icin ses seviyesi esigi.
- `confidence_threshold`: Nota tahmininin kabul edilmesi icin gereken guven.
- `attack_frames`: Yeni notayi kabul etmek icin gereken art arda kare sayisi.
- `release_ms`: Son guvenilir nota tespitinden sonra tusun birakilmasi icin beklenecek sure. Varsayilan 100 ms; kisa algilama kesintileri sirasinda tusun basili kalmasini saglar.

Yanlis nota algilanirsa once mikrofon mesafesini ve ortam gurultusunu kontrol edin. Ardindan `rms_threshold`, `confidence_threshold` ve `max_note_cents` degerlerini kucuk adimlarla ayarlayin.

## Tus davranisi

Program ayni anda en fazla bir eslestirilmis klavye tusunu basili tutar. Melodika tek sesli calim icin tasarlanmistir. Ayni anda birden fazla nota calinirsa bu ilk surum tek bir temel frekans secmeye calisir; polifonik ayristirma hedeflenmemistir.

Klavye girdisi Windows `SendInput` API'siyle gonderilir ve o anda odakta olan uygulamaya ulasir. Canli moddayken hedef uygulamanin odakta olmasi gerekir.

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
