"""Local preflight for a size budget. No archive is written."""
from probe import HERE,predict
import argparse,subprocess,sys
from pathlib import Path

def num(x):
    return f'{x:,}'.replace(',','.')

def main():
    p=argparse.ArgumentParser(description='Dự báo dung lượng DX-Audio V2 trước khi nén.')
    p.add_argument('input',type=Path,nargs='+')
    p.add_argument('--mode',choices=['auto','fast','score'],default='auto')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--bytes',type=int,help='Dung lượng mục tiêu, tính theo byte')
    g.add_argument('--save',type=int,default=35,help='Mức giảm mục tiêu theo phần trăm')
    args=p.parse_args()
    if not (0<=args.save<=100) or (args.bytes is not None and args.bytes<=0):
        p.error('Kiểm tra lại mục tiêu.')
    if not (HERE/'build'/'probe').exists():
        subprocess.run([sys.executable,str(HERE/'build.py')],check=True)
    for path in args.input:
        b=path.read_bytes()
        n=len(b)
        if not n or b[:2] in [b'DV',b'DW',b'MS'] or b[:3]==b'DXV':
            raise ValueError('Chỉ nhận tệp MP3 gốc.')
        target=args.bytes if args.bytes is not None else n*(100-args.save)//100
        print(f'{path.name}   |   Gốc {num(n)} byte   |   Mục tiêu ≤ {num(target)} byte')
        def show(r):
            size=r['predicted_bytes']
            print(f"  {r['mode']:<6} {num(size)} byte   |   giảm {100*(1-size/n):.3f}%   |   {r['elapsed_s']:.2f} s")
        if args.mode!='score':
            f=predict(b,'fast');show(f)
            lo,hi=f['empirical_low_bytes'],f['empirical_high_bytes']
            print(f'  Khoảng tham khảo {num(lo)} đến {num(hi)} byte.')
            print('  Khả năng đạt cao.' if hi<=target else '  Khó đạt.' if lo>target else '  Sát ngưỡng, chưa kết luận.')
            if args.mode=='fast' or (hi<=target or lo>target):continue
        r=predict(b,'score');show(r)
        upper=r['v2_ceiling_bytes']
        print(f'  Cận trên ước tính cho V2 là {num(upper)} byte.')
        print('  Trong ngân sách theo mô hình.' if upper<=target else '  Chưa xác nhận đạt ngân sách.')
    print('Dự báo cho DXV2. Không xác định mức nén tối ưu của mọi thuật toán.')

if __name__=='__main__':main()
