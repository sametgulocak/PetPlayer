# PetPlayer
## ⬇️ [PetPlayer'ı indir (Windows 10/11, 64-bit)](https://github.com/samethazretleri/PetPlayer/releases/latest/download/PetPlayer-Setup.exe)

İndirilen dosyayı çalıştır. Windows uyarı verirse **Ek bilgi → Yine de çalıştır**.

Python, PySide6 ve libmpv ile yazılmış video oynatıcı.

## Özellikler

- Altyazı ve ses parçası seçimi
- Kaldığın yerden devam ve son izlenenler
- Zaman çubuğunda kare önizlemesi
- 5 / 10 / 20 saniyelik atlama, hız ayarı, kare kare ilerleme
- Videonun sağ yarısına basılı tutunca 2x
- Kısayol listesi: `F1`

## Windows'ta çalıştırma

1. Python'u kur.
2. [mpv kurulum sayfasındaki](https://mpv.io/installation/) `mpv-dev` arşivinden
   `libmpv-2.dll` dosyasını proje klasörüne koy.
3. PowerShell'de:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

## Kurulum dosyası üretme

`build.bat` dosyasını çalıştır, ardından `installer.iss` dosyasını
[Inno Setup](https://jrsoftware.org/isdl.php) ile derle.

## Lisans

GPL-3.0. Ayrıntılar `LICENSE` dosyasında.

## Linux (CachyOS / Arch)

```bash
sudo sh -c 'printf "\n[petplayer]\nSigLevel = Optional TrustAll\nServer = https://github.com/samethazretleri/PetPlayer/releases/download/repo\n" >> /etc/pacman.conf'
sudo pacman -Syu petplayer
```

İlk komut yalnızca bir kez çalıştırılır. Paket imzasızdır.
