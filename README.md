# monitor-precos

Monitor simples de precos em JSON com suporte a leitura direta de arquivos gerados pelo scraper.py.

## Uso manual
python monitor.py --item "SSD 1TB" --preco 305.00 --alvo 310.00

## Ler preco direto de arquivo do scraper
python monitor.py --item "Item 1" --fonte ../scraper-csv/dados.json --indice 1 --alvo 100.00
