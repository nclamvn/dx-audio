"""Reproduce all 28 MP3 inputs from local CC0 files. FFmpeg 7.1.6 Debian build."""
from pathlib import Path
import hashlib,shutil,subprocess,argparse,json
HERE=Path(__file__).resolve().parent
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def prepare(src,out):
    out.mkdir(exist_ok=False,parents=True)
    for r in json.loads((HERE/'panel.json').read_bytes()):
        dest=out/(r['id']+'.mp3')
        if r['encoder']=='original':
            source=src/dest.name
            if digest(source)!=r['sha256']:raise ValueError(source)
            shutil.copyfile(source,dest)
        else:
            source=src/(r['source']+'.ogg')
            if digest(source)!=r['source_sha256']:raise ValueError(source)
            subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(source),'-map','0:a:0','-map_metadata','-1',
                            '-ss',str(r['start']),'-t','30','-ar','44100','-ac',str(r['channels']),
                            '-c:a',r['encoder'],'-b:a','128k',str(dest)],check=True)
        if dest.stat().st_size!=r['bytes'] or digest(dest)!=r['sha256']:raise ValueError(dest)
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(dest),'-map','0:a:0','-f','null','-'],check=True)
        print('OK',dest)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path);cli.add_argument('dest',type=Path)
    a=cli.parse_args()
    prepare(a.source,a.dest)
