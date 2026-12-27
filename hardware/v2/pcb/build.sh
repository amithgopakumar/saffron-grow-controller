#!/bin/sh
# The whole board from the scripts:  EDA_SESSION=<id> sh build.sh
set -e; cd "$(dirname "$0")"
python3 place.py; python3 copper.py; python3 easyeda.py apply; python3 easyeda.py route; python3 easyeda.py read; python3 finish.py; python3 easyeda.py pour; python3 easyeda.py read
