"""Local ranking from our spectra PLUS fresh runs of Java TCAS and both Python tasks."""
import sb,dd,tcas,pw
from common import OUT
OUT.mkdir(exist_ok=True)
for module in (tcas,pw,dd,sb):
    print(module.__name__,flush=True)
    module.run()
