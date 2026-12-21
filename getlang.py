import csv,subprocess,concurrent.futures,pathlib
def get(row):
 i,b,f,*_=row
 base='https://raw.githubusercontent.com/rjust/defects4j/master/framework/projects/Lang/'
 def fetch(url,path):
  if not pathlib.Path(path).exists():subprocess.run(['curl','-fsSL','--retry-all-errors','--retry','4','--max-time','90',url,'-o',path],check=True)
 fetch(base+'patches/'+i+'.src.patch',i+'.src.patch')
 fetch(base+'trigger_tests/'+i,i+'.trigger')
 fetch('https://codeload.github.com/apache/commons-lang/zip/'+f,'lang'+i+'.zip')
with concurrent.futures.ThreadPoolExecutor(2) as e:list(e.map(get,list(csv.reader(open('active-bugs.csv')))[1:]))
