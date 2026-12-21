import tarfile,json,gzip,pathlib,re
ids={x[0] for x in json.load(gzip.open('data/dd_reference.json.gz')) if x[0][0].isdigit()}
dst=pathlib.Path('raw/cf')
with gzip.open('raw/cf.tgz','rb') as src, tarfile.open(fileobj=src,mode='r|',bufsize=65536) as z:
    for e in z:
        z.members.clear()
        k=e.name.split('/')
        if len(k)!=3 or k[1] not in ids or not e.isfile():continue
        if not re.fullmatch(r'[\w-]+\.c|(?:heldout-)?input-[\w-]+',k[2]):continue
        f=dst/k[1]/k[2]
        f.parent.mkdir(exist_ok=True,parents=True)
        f.write_bytes(z.extractfile(e).read())
assert len(list(dst.iterdir()))==102
