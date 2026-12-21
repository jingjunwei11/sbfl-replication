import tarfile,json,gzip,pathlib,re
ids={x[0] for x in json.load(gzip.open('data/dd_reference.json.gz')) if x[0][0].isdigit()}
dst=pathlib.Path('raw/cf')
try:
 with tarfile.open('raw/cf.tgz','r|gz',bufsize=1<<20) as z:
    for e in z:
        k=e.name.split('/')
        if len(k)!=3 or k[1] not in ids or not e.isfile():continue
        if not re.fullmatch(r'[\w-]+\.c|(?:heldout-)?input-[\w-]+',k[2]):continue
        f=dst/k[1]/k[2]
        f.parent.mkdir(exist_ok=True,parents=True)
        f.write_bytes(z.extractfile(e).read())
except tarfile.ReadError:raise
assert len(list(dst.iterdir()))==102
