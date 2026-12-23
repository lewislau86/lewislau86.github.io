"""Generate deterministic teaching diagrams for Qwen3Guard Stream chapters.

The values are protocol examples from the chapter, not model measurements.
"""
from html import escape
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / 'docs/public/qwen3guard/figures'
OUT.mkdir(parents=True, exist_ok=True)

def text(x,y,s,color='#142b45',size=18,weight=500,anchor='middle'):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'

def rect(x,y,w,h,fill='#eaf0f9',rx=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"/>'

def save(name,title,subtitle,body,height):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {height}" font-family="system-ui, PingFang SC, sans-serif">
<rect width="100%" height="100%" rx="14" fill="#f9fbff"/>{text(28,39,title,size=23,weight=700,anchor='start')}{text(28,68,subtitle,color='#485f76',size=16,anchor='start')}{body}</svg>\n'''
    (OUT/name).write_text(svg, encoding='utf-8')

def timeline():
    body=[]
    import re
    record = (OUT.parent / "outputs/stream-delivery.txt").read_text().splitlines()
    hold, delivered, _ = map(int, re.findall(r"\d+", record[0]))
    _, total, exposed = map(int, re.findall(r"\d+", record[-1]))
    assert total == hold + delivered
    labels = [("已交付",delivered,"#087365",390),("安全前缀",total-exposed,"#b45309",530),("首次检出",total,"#2255b7",682)]
    body.append(text(32,116,"回放时的累计 Token 数",color="#485f76",size=16,anchor="start"))
    body.append('<path d="M72 155H705" stroke="#afbed1" stroke-width="3"/>')
    for label,pos,color,dest in labels:
        x=72+pos*4.8
        body.append(f'<path d="M{x} 137V165L{dest} 191" fill="none" stroke="{color}" stroke-width="2"/>')
        body.append(text(dest,215,label,color,size=16,weight=650))
        body.append(text(dest,239,str(pos),color,size=16))
    body.append(rect(72,272,460,54,'#e4edff'))
    body.append(text(302,306,f"读到 {total} 个 Token，暂存末尾 {hold} 个",color='#2255b7',size=17,weight=650))
    body.append(text(32,372,'这些数字是协议示例，用来说明交付与检测的关系。',color='#485f76',size=16,anchor='start'))
    save('stream-delivery-timeline.svg','风险检测与客户端交付不在同一时刻','先看风险起点，再看首次检出和已交付前缀。',''.join(body),410)

def boundaries():
    body=[]
    rows=[('字节','HTTP/SSE 传输', '#dce8ff'),('事件','data: 帧', '#dce8ff'),('字符','UTF-8 解码', '#d6f2eb'),('token','审核 tokenizer', '#fff0df')]
    for i,(name,note,color) in enumerate(rows):
        y=108+i*76
        body.append(rect(70,y,620,52,color))
        body.append(text(160,y+33,name,size=19,weight=700))
        body.append(text(440,y+33,note,size=17))
        if i<3: body.append(text(380,y+70,'↓',color='#485f76',size=20))
    body.append(text(380,430,'只有最后一层可以直接作为 Stream 的 token 输入候选',color='#485f76',size=16))
    save('stream-boundaries.svg','SSE 事件不等于 tokenizer token','从左到右或从上到下读取转换边界。',''.join(body),462)

timeline(); boundaries()
