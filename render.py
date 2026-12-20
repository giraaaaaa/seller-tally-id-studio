"""Render original type and diagrams for a Seller Tally campaign. Does not post."""
import json, re, subprocess, sys, shutil
from pathlib import Path
from functools import lru_cache
from datetime import date
from PIL import Image, ImageFont, ImageDraw

root = Path(__file__).resolve().parent
day = date.fromisoformat(sys.argv[1])
out = root / 'daily' / day.isoformat()
brief = json.loads((out / 'brief.json').read_text())
video, pin = brief['video'], brief['pin']
assert len(video['steps']) == 3 and len(pin['steps']) == 4
assert 0 < len(pin['title']) <= 100 and 0 < len(pin['description']) <= 500
assert 0 < len(pin['alt']) <= 500 and 0 < len(video['caption']) <= 2200
assert re.fullmatch(r'/id/[a-z0-9-]+/',pin['path'])
assert re.fullmatch('[a-z0-9_]+',pin['campaign'])
for d in (video,pin):
    assert d['topic'] in ('Shopee Affiliate','TikTok Affiliate')
url = ('https://seller-tally.frostydill19.chatgpt.site'+pin['path']+
       '?utm_source=pinterest&utm_medium=organic_social&utm_campaign=id_'+
       pin['campaign']+'_'+day.strftime('%Y%m%d'))
mp4 = out/'video.mp4'
if (out/'submitted.json').exists():
    sys.exit('Review submitted.json before rebuilding. Use the existing assets for a partial run.')
ink, lime, milk, accent, soft = [
    ('#0c3e34','#cefb79','#fcfbef','#ffb488','#23584e'),
    ('#172d49','#84eacb','#fffaeb','#ffd471','#294664'),
    ('#392342','#f8da77','#fff9ee','#fda996','#553b63')
][day.toordinal()%3]

@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype(('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf' if sys.platform=='linux' else '/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf'),size)

def block(x,y,w,h,s,size,color,bold=True,minimum=32,align='left'):
    for n in range(size,minimum-1,-1):
        f = font(n,bold)
        lines = ['']
        for word in s.split():
            if f.getlength((lines[-1]+' '+word).strip())>w:
                lines.append(word)
            else:
                lines[-1]=(lines[-1]+' '+word).strip()
        if len(lines)*n*1.17<=h and all(f.getlength(l)<=w for l in lines):
            for j,l in enumerate(lines):
                draw.text((x if align=='left' else x+w,y+j*int(n*1.17)),l,font=f,fill=color,anchor='lt' if align=='left' else 'rt')
            return
    raise ValueError('Shorten text: '+s)

def rect(x,y,w,h,c,r=26):
    draw.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=c)

def brand(y,topic):
    for dx,dy,width in [(7,0,59),(12,25,32)]:
        x=71+dx
        draw.polygon([(x,y+dy),(x+width,y+dy),(x+width-10,y+dy+16),(x-10,y+dy+16)],fill=lime)
    draw.ellipse((125,y+25,141,y+41),fill=milk)
    block(164,y,307,60,'Seller Tally',46,milk)
    block(470,y+7,468,55,topic.upper(),34,lime,align='right')

def poster():
    global draw
    canvas=Image.new('RGB',(1080,1620),ink)
    draw=ImageDraw.Draw(canvas)
    brand(86,pin['topic'])
    block(76,220,925,300,pin['hook'],95,milk,minimum=56)
    block(76,529,925,85,pin['intro'],42,lime,minimum=31)
    rect(65,647,950,508,milk,38)
    for j,(key,value) in enumerate(pin['steps']):
        y=705+119*j
        block(103,y,385,91,key,38,ink,False,32)
        block(505,y,467,91,value,42,ink,True,34,'right')
        if j<3: draw.line((107,y+87,971,y+87),fill='#cbcfcb',width=2)
    block(76,1218,925,106,pin['result'],85,lime,minimum=50)
    block(76,1345,925,89,pin['formula'],46,milk)
    rect(67,1464,946,100,accent,50)
    block(115,1493,795,64,pin['cta'],43,ink)
    draw.line([(927,1512),(961,1512)],fill=ink,width=6)
    draw.line([(944,1495),(962,1512),(944,1529)],fill=ink,width=6)
    if '--layout' not in sys.argv: canvas.save(out/'pin.png')
    return canvas

def card(i):
    global draw
    canvas=Image.new('RGB',(1080,1920),ink)
    draw=ImageDraw.Draw(canvas)
    brand(206,video['topic'])
    if i==0:
        block(75,445,855,490,video['hook'],129,milk,minimum=66)
        for k,(label,_,_) in enumerate(video['steps']):
            rect(74,990+139*k,844,115,soft)
            block(112,1020+139*k,120,74,'0'+str(k+1),54,accent)
            block(237,1020+139*k,645,70,label,53,milk)
        block(75,1442,850,110,video['intro'],46,lime)
    elif i<4:
        label, title, body = video['steps'][i-1]
        block(75,462,851,330,title,98,milk,minimum=56)
        rect(74,840,846,547,milk,46)
        block(122,906,736,93,label,60,ink)
        draw.line((122,1011,860,1011),fill=ink,width=3)
        block(122,1060,741,290,body,58,ink,False,37)
        for j in range(3): rect(74+j*285,1450,268,19,lime if j==i-1 else soft,9)
    else:
        block(75,453,850,391,video['cta'],108,lime,minimum=65)
        rect(75,915,845,417,soft,40)
        block(129,990,725,294,video['action'],57,milk,True,42)
        block(75,1433,850,80,'Kode '+video['code'] if 'code' in video else 'Seller Tally Indonesia',59,accent)
    return canvas

if '--layout' in sys.argv:
    from lessons import START, build, timedelta
    for offset in range(365):
        issue=build(START+timedelta(days=offset))
        video, pin=issue['video'], issue['pin']
        try:
            poster()
            for frame_id in range(5):
                card(frame_id)
        except ValueError:
            print('Layout failure on day',offset)
            raise
    print('365 editions passed text fitting')
    sys.exit(0)

pinimg=poster()
cards=[card(i) for i in range(5)]
sheet=Image.new('RGB',(1296,384),'#ffffff')
for i,im in enumerate(cards+[pinimg]):
    sheet.paste(im.resize((216,im.height//5)),(i*216,0))
sheet.save(out/'preview.jpg',quality=92)
if '--preview' in sys.argv: sys.exit(0)
ff=lambda name: shutil.which(name) or '/opt/homebrew/bin/'+name
tmp=out/'rendering.mp4'
args=[ff('ffmpeg'),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
      '-framerate','12','-i','pipe:0','-f','s16le','-ar','48000','-ac','1','-i',str(root/'jingle.pcm'),
      '-c:v','libx264','-threads','3','-preset','veryfast','-r','30','-pix_fmt','yuv420p',
      '-crf','18','-movflags','+faststart','-c:a','aac','-b:a','128k',str(tmp)]
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    for i,im in enumerate(cards):
        for k in range(48):
            frame=im.copy()
            if i and k<5:
                frame.paste(cards[i-1],(-int(1080*(1-(1-k/5)**3)),0))
            draw=ImageDraw.Draw(frame)
            rect(75,337,846,13,soft,6)
            rect(75,337,int(846*(i*48+k+1)/240),13,lime,6)
            proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
probe=json.loads(subprocess.check_output([ff('ffprobe'),'-v','error','-show_streams','-of','json',str(tmp)]))
v,a=probe['streams']
assert (v['width'],v['height'],v['codec_name'],a['codec_name'])==(1080,1920,'h264','aac')
assert all(abs(float(x['duration'])-20)<0.2 for x in (v,a))
tmp.replace(mp4)
(out/'pin-url.txt').write_text(url+'\n')
print(mp4,out/'pin.png',url,sep='\n')
