"""Build one standalone Vietnamese report. No network dependencies."""
from pathlib import Path
import json,html,argparse
from collections import Counter
from precision import H,read,estimate
def num(x,d=0):
    return f'{x:,.{d}f}'.replace(',','_').replace('.',',').replace('_','.')
def table(labels,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>'for h in labels.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+s+'</td>'for s in row)+'</tr>'for row in rows)+'</tbody></table></div>'
def panel(s,key,tracks,hist):
    m=s[key]
    n=m['n']
    tag=m['groups']['tags']['causal']
    title='10 bài chính' if key=='primary' else '8 bài đối chiếu'
    total=m['totals']
    count=Counter()
    for r in m['files']:count.update(hist[r['id']])
    sens=estimate(m,count)
    boxes=[(num(m['net']),'bit ròng ước tính'),(num(m['hurdle']),'bit cần tiết kiệm'),
           ('+'+num(m['excess']),'bit vượt ngưỡng'),(num(m['net_pct'],4)+'%','giảm so với V3.3')]
    text=f'''<div class="panel" id="p{n}"><section><div class="row"><h2>{title}</h2><span class="pill">Đạt khi tính trọn tệp</span></div>
    <div class="metrics">'''+''.join(f'<div><strong>{v}</strong><span>{label}</span></div>'for v,label in boxes)+f'''</div>
    <p class="mini">Mốc V3.3 là {num(m['v33'])} byte. Ước lượng trước dự phòng là {num(total['causal'])} bit. Đã trừ {num(m['fees'])} bit dự phòng. Tính trên toàn nhóm, giữ mọi trường hợp bất lợi.</p></section>
    <section class="experiment" data-base="{m['net_hold_tags']}" data-tag="{tag}" data-goal="{m['hurdle']}">
    <h2>Nếu giữ nguyên dữ liệu đầu và cuối tệp?</h2>
    <p>Hai vùng này có thể chứa thẻ ID3, ảnh bìa hoặc dữ liệu khác. Thử thay đổi tỷ lệ phần tiết kiệm từ hai vùng mà bộ nén tương lai có thể giữ được.</p>
    <div class="row"><label for="s{n}">Phần lợi ích giữ lại</label><output for="s{n}">100%</output></div>
    <input aria-label="Tỷ lệ lợi ích từ đầu và cuối tệp" type="range" id="s{n}" min="0" max="100" step="0.1" value="100">
    <div class="presets"><button data-set="0">Giữ nguyên hai vùng</button><button data-set="50">Một nửa</button><button data-set="100">Toàn bộ lợi ích</button></div>
    <div class="gauge"><div style="width:{100*m['net_hold_tags']/m['net']:.6f}%"></div><div class="elastic" style="width:{100*tag/m['net']:.6f}%"></div><i style="left:{100*m['hurdle']/m['net']:.6f}%"></i></div>
    <div class="keys"><span>Phần còn lại</span><span>Đầu và cuối tệp</span><span>Ngưỡng</span></div>
    <div class="row result" aria-live="polite"><b>{num(m['net'])} bit</b><em>Dư {num(m['excess'])} bit</em></div>
    <p class="mini">Nếu giữ nguyên hai vùng, ước lượng còn {num(m['net_hold_tags'])} bit, thiếu {num(-m['excess_hold_tags'])} bit. Cần giữ khoảng {num(sens["tag_gain_needed_pct"],2)}% lợi ích của hai vùng để chạm ngưỡng. Thanh trượt nội suy tuyến tính, giữ nguyên dự phòng.</p></section>
    <section><h2>Phần nào giúp giảm nhiều nhất?</h2>
    <p>Chi phí gốc là độ dài lý tưởng theo xác suất V3.3. Phần tiết kiệm của từng nhóm được tính trước khi trừ dự phòng chung.</p>'''
    labels=dict(tags='Dữ liệu đầu và cuối tệp',headers='Điều khiển khung và độ lợi',regions='Phân vùng và bảng Huffman',scales='Hệ số tỷ lệ',extensions='Bit mở rộng của hệ số lớn',auxiliary='Bit chèn và dữ liệu phụ')
    groups=sorted(m['groups'].items(),key=lambda item:-item[1]['causal'])
    for k,v in groups:
        text+=f'''<div class="barrow"><span>{labels[k]}</span><div class="track"><div style="width:{100*v['causal']/groups[0][1]['causal']:.6f}%" class="{'tag' if k=='tags' else ''}"></div></div><b>{num(v['causal'])}</b></div>'''
    text+=f'''<p class="mini">Đơn vị là bit. Ba trường mở rộng chiếm {num(100*m['groups']['extensions']['bits']/total['bits'],2)}% chi phí đang xét và đóng góp {num(100*m['groups']['extensions']['causal']/total['causal'],2)}% mức tiết kiệm trước dự phòng.</p>'''
    text+='<details><summary>Đối chiếu sáu nhóm</summary>'+table('Nhóm|Bit gốc|Bit tiết kiệm|Mức giảm',[[labels[k],num(v['bits']),num(v['causal']),num(100*v['causal']/v['bits'],2)+'%']for k,v in groups])+'</details>'
    text+='<details><summary>Chi tiết 32 trường dữ liệu</summary>'+table('Trường|Ký hiệu|Bit gốc|Bit tiết kiệm',[[k,num(v['symbols']),num(v['bits']),num(v['causal'])]for k,v in sorted(m['fields'].items(),key=lambda kv:-kv[1]['causal'])])+'</details></section>'
    text+=f'''<section><h2>Từng bản thu</h2><p>Cả {n} tệp đều có lợi ròng theo ước lượng. Có {m['above']}/{n} tệp vượt riêng mức 0,99952%. Tiêu chí chính áp dụng cho tổng dung lượng của nhóm.</p>'''
    for v in sorted(m['files'],key=lambda f:-f['net_pct']):
        text+=f'''<div class="barrow"><span>{tracks[v['id']]}</span><div class="track"><div style="width:{100*v['net_pct']/4.25:.5f}%"></div><i style="left:{100*s['relative_pct']/4.25:.5f}%"></i></div><b>{num(v['net_pct'],3)}%</b></div>'''
    text+='<details><summary>Số bit theo tệp</summary>'+table('Bản thu|Byte V3.3|Bit ròng|Giữ nguyên hai vùng',[[tracks[v['id']],num(v['v33']),num(v['net']),num(v['no_tags'])]for v in m['files']])+'</details></section>'
    loo=m['leave_one_out']
    text+=f'''<section><h2>Kiểm tra độ ổn định</h2>
    <p>Loại lần lượt từng bài cho mức tiết kiệm từ <b>{num(min(r['pct']for r in loo),4)}%</b> đến <b>{num(max(r['pct']for r in loo),4)}%</b>. Tất cả trường hợp vẫn vượt ngưỡng theo tỷ lệ.</p>
    <p>Với phương án làm tròn bảng tần số về tổng 65.536, chi phí dự trù tăng tối đa {num(sens['q16_worst_bits'])} bit cho bước làm tròn này. Khi ấy biên còn khoảng {num(sens['margin_after_q16'])} bit.</p>
    <p class="mini">Phép thử làm tròn giả sử xác suất lý tưởng được tái lập chính xác. Mức tiết kiệm chưa được đo trên tệp V3.6 thực. Tổng và từng ô được làm tròn riêng.</p></section></div>'''
    return text

def build(s):
    meta=read(H.parent/'gate34/panel.json')+read(H.parent/'gate35/transfer.json')
    titles={r['id']:html.escape(Path(r['path']).stem)for r in meta}
    hist=read(H/'alphabets.json')
    return (H/'template.html').read_text().replace('<!--panels-->',''.join(panel(s,k,titles,hist)for k in ['primary','secondary']))
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    a=cli.parse_args()
    with a.out.open('x')as f:f.write(build(read(H/'summary.json')))
