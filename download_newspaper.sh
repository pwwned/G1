#!/bin/bash
# Script to download the newspaper PDF from the Plovdiv Digital Library
# Source: https://digital.libplovdiv.com

PDF_URL="https://digital.libplovdiv.com/asset/default/cfd40f16-d33d-4c17-9bc5-31920af303b5.pdf"
OUTPUT_FILE="newspaper.pdf"

echo "Downloading newspaper PDF..."
curl -L -o "$OUTPUT_FILE" "$PDF_URL"

if [ -s "$OUTPUT_FILE" ]; then
    echo "Downloaded successfully: $OUTPUT_FILE ($(du -h "$OUTPUT_FILE" | cut -f1))"
else
    echo "Direct download failed. Trying with browser headers..."
    curl -L -o "$OUTPUT_FILE" \
        -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
        -H "Referer: https://digital.libplovdiv.com/" \
        "$PDF_URL"

    if [ -s "$OUTPUT_FILE" ]; then
        echo "Downloaded successfully: $OUTPUT_FILE ($(du -h "$OUTPUT_FILE" | cut -f1))"
    else
        rm -f "$OUTPUT_FILE"
        echo "Download failed. Please download manually from your browser:"
        echo "$PDF_URL"
    fi
fi
