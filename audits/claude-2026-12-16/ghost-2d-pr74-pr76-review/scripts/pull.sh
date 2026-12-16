#!/bin/bash
# usage: pull.sh REPO TAG DEST   fetch a public image's amd64 layers over the registry HTTP API and unpack them (no daemon needed)
set -e; repo=$1; tag=$2; dest=$3; mkdir -p $dest/root $dest/layers; cd $dest
tok=none
A="Accept: application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json"
curl -s -H "$A" https://mirror.gcr.io/v2/$repo/manifests/$tag > index.json
dig=$(python3 -c "import json;j=json.load(open('index.json'));print(next(m['digest'] for m in j['manifests'] if m['platform']['architecture']=='amd64' and m['platform']['os']=='linux'))")
echo $dig > digest.txt
curl -s -H "$A" https://mirror.gcr.io/v2/$repo/manifests/$dig > manifest.json
for l in $(python3 -c "import json;print(' '.join(x['digest'] for x in json.load(open('manifest.json'))['layers']))"); do
  curl -sL --retry 4 https://mirror.gcr.io/v2/$repo/blobs/$l -o layers/${l#sha256:}.tgz
  echo "${l#sha256:}  layers/${l#sha256:}.tgz" | sha256sum -c - >> verify.log
  tar -xzf layers/${l#sha256:}.tgz -C root --exclude='dev/*' 2>> tar.log || true
  rm layers/${l#sha256:}.tgz
done; echo done > done.txt
