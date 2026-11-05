from pathlib import Path
import json,hashlib,sys
import pypdf,pypdfium2
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';S=L/'rights_collection/sources';P=L/'rights_notice_increment'
sys.stdout.reconfigure(encoding='utf8')
spec=[('3583_2019','413d25d1efa9c78e82f3113e',[39]),('3583_2024','9b084fa9b712e9f8136e8696',[44]),('6491_2020','1ba3692327f781adbbf840fe',[45]),('9935_108','926593f773433507e0752a2d',[36,38]),('6230_dividend_info','8ea267a654ff90a4d36ad9d9',[1])]
out=[]
for name,stem,pages in spec:
 body=S/(stem+'.body');reader=pypdf.PdfReader(body);pdf=pypdfium2.PdfDocument(str(body))
 for page in pages:
  text=reader.pages[page-1].extract_text();image=P/(name+f'_p{page:03d}_20261105.png')
  if not image.exists():pdf[page-1].render(scale=1.7).to_pil().save(image)
  out.append(dict(name=name,source_sha256=hashlib.sha256(body.read_bytes()).hexdigest(),page=page,text=text,render=str(image.relative_to(R)),render_sha256=hashlib.sha256(image.read_bytes()).hexdigest()))
  print(name,page,text)
(L/'recovered_primary_exact_pages_20261105.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
