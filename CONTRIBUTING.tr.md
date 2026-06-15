# Katki Rehberi

[English](CONTRIBUTING.md)

1. Depoyu fork edin ve amaca yonelik bir branch olusturun.
2. Python 3.11 sanal ortami olusturun.
3. `python -m pip install -r requirements-dev.txt` ile gelistirme bagimliliklarini kurun.
4. Davranis degisiklikleri icin test ekleyin veya mevcut testleri guncelleyin.
5. `python -m ruff check app dashboard scripts tests` komutunu calistirin.
6. `python -m pytest -q` komutunu calistirin.
7. Depodaki sablonu kullanarak pull request acin.

Degisiklikleri odakli tutun; `.env`, gercek fatura veya hassas veri commit etmeyin.
Kullaniciya gorunen metinleri uygun oldugunda Ingilizce ve Turkce guncelleyin.
