#!/bin/sh
# Upload only the offline demo to an existing private S3 bucket.
set -eu
: "${DEALLENS_BUCKET:?Choose a private S3 bucket}"
cd "$(dirname "$0")/../web"
npm ci
npm run build
aws s3 cp DealLens.html "s3://$DEALLENS_BUCKET/deallens/$(git rev-parse --short HEAD)/DealLens.html" --sse AES256 --content-type text/html
