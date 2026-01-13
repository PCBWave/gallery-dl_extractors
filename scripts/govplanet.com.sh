#!/bin/bash

source ~/miniconda3/etc/profile.d/conda.sh

conda activate gallery-dl

conda info

BASE_URL=https://www.govplanet.com/jsp/s/search.ips?

GDL_BASE_DIR=

cd "$GDL_BASE_DIR"

GDL_OPTIONS="--verbose --limit-rate 1M --sleep 0.5-25 --download-archive ./gallery-dl/govplanet/archive.txt"

printf "\n\n\nyou are here\n\n\n $PWD"

# example
# SEARCH_URL_1=$BASE_URL"c=1000"
# c=1000
# automobiles

SEARCH_URL_1=

SEARCH_URL_2=

SEARCH_URL_3=



gallery-dl $GDL_OPTIONS $SEARCH_URL_1 $SEARCH_URL_2 $SEARCH_URL_3
