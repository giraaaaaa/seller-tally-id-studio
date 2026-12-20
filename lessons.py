"""Build the daily Indonesian edition. No external model or API credits."""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

WIB = timezone(timedelta(hours=7))
START = date(2026,12,21)
ROOT = Path(__file__).resolve().parent
SITE = 'https://seller-tally.frostydill19.chatgpt.site'
SHOP, TIK = 'Shopee Affiliate', 'TikTok Affiliate'
VIDEO, LIVE, STREAM, FLOW = ('/id/'+s+'/' for s in (
    'cara-membuat-video-shopee-affiliate','cara-live-di-shopee',
    'cara-live-di-tiktok','cara-kerja-tiktok-affiliate'))

# Hook, prop, action, evidence to report. Never invent results.
TESTS = [
('Kotak makan ini bocor?', 'Kotak makan', 'Isi air dan tutup rapat. Balik di atas tisu putih.', 'Rekam kondisi tisu'),
('Laptop 14 inci muat?', 'Tas laptop', 'Masukkan laptop beserta charger lalu tutup ritsleting.', 'Sebutkan ukuran laptop'),
('Meja kecil, muat dua layar?', 'Meja kerja', 'Ukur lebar kaki kedua monitor. Sisakan tempat untuk mouse.', 'Ukur ruang yang tersisa'),
('Rak ini pas di sudut?', 'Rak dapur', 'Tempel meteran dari dinding sampai ke tepi rak.', 'Tunjukkan jarak ke pintu'),
('Berapa lama es bertahan?', 'Tumbler', 'Catat jam saat es masuk. Periksa lagi setelah dua jam.', 'Tampilkan jam dan sisa es'),
('Tripod goyang saat diketik?', 'Tripod mini', 'Rekam layar HP di tripod saat kamu mengetik di meja.', 'Perlihatkan getaran asli'),
('Pouch ini muat berapa kabel?', 'Pouch kabel', 'Masukkan kabel satu per satu, lalu tutup ritsleting.', 'Hitung kabel yang muat'),
('Lampu belajar bikin silau?', 'Lampu meja', 'Kunci eksposur kamera. Arahkan lampu ke buku mengilap.', 'Tunjukkan pantulan cahaya'),
('Botol bisa dibuka satu tangan?', 'Botol minum', 'Pegang botol yang sudah terisi. Buka tutupnya sambil berdiri.', 'Tampilkan cara menguncinya'),
('Kabel 1 meter cukup?', 'Kabel USB', 'Ukur jalur dari stopkontak ke dudukan HP, termasuk tekukan.', 'Ukur sisa panjang kabel'),
('Kardus besar muat di troli?', 'Troli lipat', 'Cek lebar alas lalu letakkan kardus kosong di atasnya.', 'Tunjukkan bagian yang menjorok'),
('Sandal pas untuk kaki lebar?', 'Sandal', 'Ukur bagian terlebar alas sandal dengan penggaris.', 'Sebutkan ukuran dan lebarnya'),
('Tirai ini tembus cahaya?', 'Tirai jendela', 'Kunci pengaturan kamera. Buka lalu tutup tirai di siang hari.', 'Bandingkan terang ruangan'),
('Es batu ini mudah dilepas?', 'Cetakan es', 'Tekan bagian bawah cetakan di atas piring. Rekam dari samping.', 'Hitung es yang keluar utuh'),
('Klip ini kuat menahan buku?', 'Klip buku', 'Buka buku di halaman tengah. Pasang klip lalu lepaskan tangan.', 'Sebutkan tebal buku'),
('Dompet tipis saat terisi?', 'Dompet kartu', 'Ukur ketebalan sebelum dan sesudah memasukkan enam kartu.', 'Bandingkan dua ukuran'),
('Mouse senyap saat diklik?', 'Mouse', 'Rekam dua mouse dengan jarak mikrofon yang sama tanpa musik.', 'Putar suara klik asli'),
('Berapa kaus muat di satu laci?', 'Laci kain', 'Lipat kaus dengan ukuran sama. Susun sampai laci bisa ditutup.', 'Sebutkan jumlah dan ukuran kaus'),
('Wadah ini bisa ditumpuk?', 'Wadah bumbu', 'Susun tiga wadah kosong di rak. Coba ambil yang paling atas.', 'Ukur tinggi ketiganya'),
('Sikat sampai ke dasar gelas?', 'Sikat botol', 'Masukkan sikat ke gelas bening yang tinggi. Rekam dari samping.', 'Ukur panjang ujung sikat'),
('Buku A5 muat di tas selempang?', 'Tas selempang', 'Masukkan buku A5 dan tempat pensil. Tutup tas tanpa menekan.', 'Tunjukkan posisi sudut buku'),
('Berapa ruang untuk kursi lipat?', 'Kursi lipat', 'Lipat kursi lalu ukur bagian tertebal di dekat engsel.', 'Bandingkan dengan celah lemari'),
('Penyangga HP menutup port?', 'Dudukan HP', 'Pasang HP dengan casing. Coba sambungkan kabel dari bawah.', 'Tunjukkan posisi konektor'),
('Gantungan ini pas di pintu?', 'Gantungan pintu', 'Ukur ketebalan pintu dan lebar celah pada kait.', 'Bandingkan kedua ukuran')
]
def rp(num):
    return 'Rp'+f'{num:,}'.replace(',','.')

def lesson(topic,path,hook,intro,steps,rows,result,formula,cta,action,body,slug):
    tags = ('#ShopeeAffiliateIndonesia '+('#ShopeeLive' if path==LIVE else '#ShopeeVideo')
            if topic==SHOP else '#TikTokAffiliateIndonesia '+('#TikTokLive' if path==STREAM else '#KomisiAffiliate'))
    return dict(topic=topic,hook=hook,intro=intro,path=path,steps=steps,cta=cta,action=action,
                caption=body+'\n\n'+cta+' di Seller Tally. Alamatnya ada di bio.\n\n'+tags+' #AffiliatePemula',
                rows=rows,result=result,formula=formula,campaign=slug,
                title=topic+' — '+hook,description=body+' '+cta+' di Seller Tally.',
                alt=hook+' '+' · '.join(k+' '+v for k,v in rows)+'. '+result+'. '+formula.rstrip('.')+'.')

def shopee(n):
    i = n//2
    hook,prop,test,proof = TESTS[i%len(TESTS)]
    if n%2==0:
        angle,tip = [
            ('Mulai dari pertanyaan', 'Dekatkan produk ke kamera dan ajukan satu pertanyaan.'),
            ('Buka dengan detail', 'Sorot bagian yang sering bikin pembeli ragu.'),
            ('Jawab lewat demo', 'Tampilkan pertanyaan di layar sebelum tes dimulai.'),
            ('Coba satu varian', 'Sebutkan varian yang diuji agar pembeli bisa mencocokkannya.')
        ][(i//len(TESTS))%4]
        return lesson(SHOP,VIDEO,hook,'Contoh naskah Shopee Video 20 detik',
            [('0–3 detik',angle,tip),('3–14 detik','Tunjukkan caranya',test),('14–20 detik',proof,'Laporkan hasil yang terlihat. Cocokkan varian di tautan.')],
            [('Produk',prop),('0–3 detik',angle),('3–14 detik','Rekam pengujian'),('14–20 detik',proof)],
            'Skrip 20 detik','Cek varian sebelum menautkan produk.','Susun skrip gratis',
            'Buka alamat di bio. Pilih Cara membuat video Shopee Affiliate.',
            f'{hook} {tip} {test} {proof} lalu sebutkan varian yang kamu uji.','demo')
    count=2+i%4
    qa=4+i%7
    minutes=5+(i*3+i//24)%9
    total=count*minutes+qa+3
    return lesson(SHOP,LIVE,f'{count} demo dalam {total} menit?',f'Contoh Shopee Live untuk {prop.lower()}',
        [('Pembukaan','Sisihkan 2 menit','Jelaskan hubungan afiliasi. Mulai dengan pertanyaan ini. '+hook),
         ('Per demo',f'{minutes} menit per varian',test),
         ('Penutup',f'{qa} menit tanya jawab',proof+'. Sisakan satu menit untuk merangkum perbedaannya.')],
        [('Pembukaan','2 menit'),('Demo',f'{count} × {minutes} menit'),('Tanya jawab',f'{qa} menit'),('Penutup','1 menit')],
        f'{minutes} menit per demo',f'{total} − 2 − {qa} − 1 = {minutes*count} menit untuk demo','Susun jadwal gratis',
        'Pilih Cara live di Shopee lewat alamat di bio. Ganti durasi dan jumlah produk.',
        f'{hook} {test} Untuk membandingkan {count} varian {prop.lower()}, beri waktu {minutes} menit per demo dan {qa} menit untuk pertanyaan. Sisakan 2 menit pembukaan dan 1 menit penutup.','rundown')

def tiktok(n):
    i=n//2
    if n%2:
        live=[30,45,60,75,90,40,50][i%7]
        prep=[10,15,20,25][i%4]
        rate=6000*(3+i%6)
        cost=1000*(3+i%11)
        fee=1000*(4+i%9)
        labor=(live+prep)*rate//60
        target=labor+cost
        orders=(target+fee-1)//fee
        title=f'LIVE {live} menit, perlu berapa order?'
        return lesson(TIK,STREAM,title,'Simulasi target komisi TikTok LIVE',
            [('Waktu kerja',f'{live+prep} menit',f'Siaran {live} menit ditambah persiapan {prep} menit. Target per jam {rp(rate)}.'),
             ('Target komisi',rp(target),f'Nilai waktu {rp(labor)} ditambah biaya {rp(cost)}.'),
             ('Pesanan valid',f'{orders} pesanan',f'Bagi {rp(target)} dengan {rp(fee)} per pesanan valid. Bulatkan ke atas.')],
            [('Persiapan',f'{prep} menit'),('Target per jam',rp(rate)),('Biaya lain',rp(cost)),('Komisi per order',rp(fee))],
            f'{orders} pesanan valid',f'Target komisi {rp(target)} termasuk biaya','Hitung target gratis',
            'Pilih Cara live di TikTok lewat alamat di bio dan masukkan biaya sendiri.',
            f'Simulasi TikTok LIVE {live} menit dengan persiapan {prep} menit. Nilai waktu {rp(labor)} ditambah biaya {rp(cost)}. Dengan komisi {rp(fee)} per pesanan valid, perlu {orders} pesanan untuk mencapai target {rp(target)}.','live')
    clicks=[100,200,250,400,500][i%5]
    waiting=1+i%3
    void=1+(i//2)%4
    valid=5+i%11
    gross=valid+waiting+void
    fee=1000*(3+i%10)
    total=valid*fee
    score=total*100//clicks
    return lesson(TIK,FLOW,f'{gross} order, berapa yang valid?', 'Simulasi komisi sebelum biaya',
        [('Status pesanan',f'{valid} pesanan valid',f'Dari {gross} pesanan, pisahkan {waiting} yang tertunda dan {void} yang batal.'),
         ('Komisi',rp(total),f'{valid} pesanan valid × {rp(fee)}. Ini simulasi sebelum biaya.'),
         ('Per 100 klik',rp(score),f'Bagi {rp(total)} dengan {clicks} klik lalu kalikan 100. Gunakan periode yang sama.')],
        [('Tertunda',str(waiting)),('Batal',str(void)),('Valid',str(valid)),('Komisi per order',rp(fee))],
        rp(score)+' / 100 klik',f'{rp(total)} ÷ {clicks} klik × 100','Bandingkan komisi gratis',
        'Pilih Cara kerja TikTok Affiliate lewat alamat di bio. Masukkan klik dan pesanan.',
        f'Contoh dari {clicks} klik dan {gross} pesanan. Ada {waiting} tertunda dan {void} batal. Komisi simulasi {valid} × {rp(fee)} = {rp(total)} sebelum biaya, setara {rp(score)} per 100 klik.','valid')

TYPES={'demo':(shopee,0,'D'),'rundown':(shopee,1,'R'),'valid':(tiktok,0,'V'),'live':(tiktok,1,'L')}

def fresh(default,preferred,prior,channel,offset):
    kind=preferred if preferred in TYPES else default['campaign']
    factory,parity,_=TYPES[kind]
    field='caption' if channel=='video' else 'description'
    def signature(copy):
        return ' '.join(copy.split('Alamatnya ada di bio.')[0].split())
    seen={signature(e[channel][field]) for e in prior}
    for attempt in range(100):
        candidate=default if attempt==0 and kind==default['campaign'] else factory(2*(offset+attempt)+parity)
        if signature(candidate[field]) not in seen:
            return candidate
    raise ValueError('Refresh the editorial library before publishing')

def build(day,choices=None,prior=()):
    n=(day-START).days
    if n==0:
        d=json.loads((ROOT/'launch.json').read_text())
        d['video']['path']=VIDEO
        return d
    # Rotate the two topics independently so both channels get demos and calculations.
    # alternate platform AND format each time a topic comes back
    idx = n//2
    s=shopee(idx+((n%2)*13)*2)
    t=tiktok(idx+((n%2)*7)*2)
    v,p=(s,t) if n%2==0 else (t,s)
    choices=choices or {}
    v=fresh(v,choices.get('tiktok'),prior,'video',n)
    p=fresh(p,choices.get('pinterest'),prior,'pin',n+31)
    code=TYPES[v['campaign']][2]+str(n+100)
    v['action']='Buka alamat di bio. Masukkan kode video di bagian Kreator Indonesia.'
    v['caption']=v['caption'].replace('Alamatnya ada di bio.', 'Alamatnya ada di bio. Masukkan kode '+code+' di bagian Kreator Indonesia.')
    return {'video':{'code':code,**{key:v[key] for key in ('topic','path','hook','intro','steps','cta','action','caption')}},
            'pin':{**{key:p[key] for key in ('topic','path','hook','intro','result','formula','cta','campaign','title','description','alt')},'steps':p['rows']}}

def editorial(day,root=ROOT):
    # Freeze the entire edition before the first write. Retries must use the same words and assets.
    ledger=root/'editions'/(str(day)+'.json')
    if ledger.exists():
        return json.loads(ledger.read_text())['lesson']
    plan=root/'daily'/'plan.json'
    choices=json.loads(plan.read_text()) if plan.exists() else {}
    history=[json.loads(f.read_text())['lesson'] for f in sorted((root/'editions').glob('*.json'))[-60:] if f.stem<str(day)]
    return build(day,choices,history)

if __name__=='__main__':
    import sys
    day=date.fromisoformat(sys.argv[1]) if len(sys.argv)>1 else datetime.now(WIB).date()
    folder=ROOT/'daily'/day.isoformat()
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'brief.json').write_text(json.dumps(editorial(day),ensure_ascii=False,indent=2)+'\n')
    print(day)
