"""
Carbon Clash – Educational Carbon Footprint Card Game
======================================================
Requirements:  pip install pygame
Run:           python carbon_clash.py

RULES (updated)
  • All players hold all 36 cards.
  • Each round the game picks a random topic (e.g. "Apple", "Laundry").
  • Every player picks ONE card from that topic group — secretly, hot-seat style.
  • CO2e values are HIDDEN during picking.
  • All picks are revealed at once — the player who chose the LOWEST CO2e wins 1 point.
  • Game ends when all topics have been played.  Most points wins.

ASSETS (optional)
  Music  → assets/music/  lobby.mp3  pick.mp3  combat.mp3  result.mp3  win.mp3
  Images → assets/images/ 01.png  02.jpg  ...  36.png   (any common image format)
"""

import pygame, sys, os, math, random

# ── Init ─────────────────────────────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

W, H = 1280, 800
screen = pygame.display.set_mode((W, H), pygame.RESIZABLE)
pygame.display.set_caption("Carbon Clash")
clock = pygame.time.Clock()

# ── Asset paths ───────────────────────────────────────────────────────────────
BASE      = os.path.dirname(__file__)
MUSIC_DIR = os.path.join(BASE, "assets", "music")
IMAGE_DIR = os.path.join(BASE, "assets", "images")
os.makedirs(MUSIC_DIR, exist_ok=True)
os.makedirs(IMAGE_DIR, exist_ok=True)

# ── Music ─────────────────────────────────────────────────────────────────────
class Music:
    SLOTS = {"lobby":"lobby","pick":"pick","combat":"combat",
             "result":"result","win":"win"}
    EXTS  = (".mp3",".ogg",".wav")

    def __init__(self):
        self.current = None
        self.volume  = 0.5
        self.muted   = False
        self._paths  = {}
        for key, stem in self.SLOTS.items():
            for ext in self.EXTS:
                p = os.path.join(MUSIC_DIR, stem+ext)
                if os.path.isfile(p):
                    self._paths[key] = p; break

    def play(self, key, loops=-1):
        if key == self.current: return
        path = self._paths.get(key)
        if not path:
            pygame.mixer.music.stop(); self.current = None; return
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0 if self.muted else self.volume)
            pygame.mixer.music.play(loops)
            self.current = key
        except Exception:
            self.current = None

    def set_vol(self, v):
        self.volume = max(0.0, min(1.0, v))
        if not self.muted: pygame.mixer.music.set_volume(self.volume)

    def toggle_mute(self):
        self.muted = not self.muted
        pygame.mixer.music.set_volume(0 if self.muted else self.volume)

music = Music()

# ── Card images ───────────────────────────────────────────────────────────────
_IMG = {}
def card_img(card_id):
    if card_id in _IMG: return _IMG[card_id]
    for ext in (".png",".jpg",".jpeg",".webp",".bmp"):
        p = os.path.join(IMAGE_DIR, card_id+ext)
        if os.path.isfile(p):
            try: _IMG[card_id] = pygame.image.load(p).convert_alpha(); return _IMG[card_id]
            except: pass
    _IMG[card_id] = None; return None

# ── Palette ───────────────────────────────────────────────────────────────────
BG       = (15, 30, 20);   PANEL  = (28, 52, 35);   PANEL2 = (20, 40, 27)
BORDER   = (55,110, 70);   TEXT   = (220,240,225);   DIM    = (110,150,120)
ACCENT   = (80,200,100);   ACC2   = (50, 160, 75);   RED    = (200, 60, 60)
GOLD     = (220,180, 60);  WHITE  = (255,255,255);   BLACK  = (0,  0,  0)

CAT = {
    "Digital":   {"bg":(30, 80,160),"lt":(180,210,255),"bd":(80, 140,230)},
    "Home":      {"bg":(130,90, 10),"lt":(255,230,160),"bd":(210,160, 50)},
    "Food":      {"bg":(20,110, 50),"lt":(170,240,185),"bd":( 60,180, 90)},
    "Transport": {"bg":(150,25, 25),"lt":(255,180,180),"bd":(220, 70, 70)},
    "Goods":     {"bg":(100,30,140),"lt":(220,180,255),"bd":(170, 90,220)},
}

# ── Card data ─────────────────────────────────────────────────────────────────
_RAW = [
    ("01","5 min web browsing - laptop",         8.2,   "Digital"),
    ("02","5 min web browsing - smartphone",     5.6,   "Digital"),
    ("03","Short email phone to phone",          0.2,   "Digital"),
    ("04","Ironing a crumpled shirt",           40.0,   "Home"),
    ("05","Apple from the garden",               0.0,   "Food"),
    ("06","Boil 1L water - gas saucepan",      115.0,   "Home"),
    ("07","Fly economy LHR-HKG return",    3500000.0,   "Transport"),
    ("08","Apple - out-of-season, frozen",     290.0,   "Food"),
    ("09","Short email laptop to laptop",        0.3,   "Digital"),
    ("10","Fly business class LHR-HKG",    10000000.0,  "Transport"),
    ("11","Recycled paperback book",           400.0,   "Goods"),
    ("12","1 litre oat milk",                  900.0,   "Food"),
    ("13","1 litre soya milk",                 970.0,   "Food"),
    ("14","1 litre UK cow's milk",            2000.0,   "Food"),
    ("15","Apple - local & seasonal",           32.0,   "Food"),
    ("16","Apple - shipped & seasonal",         80.0,   "Food"),
    ("17","Regular paperback book",           1000.0,   "Goods"),
    ("18","100g carrots - shipped in Europe",   90.0,   "Food"),
    ("19","Laundry 30C - line dried",          330.0,   "Home"),
    ("20","Electric delivery van",             150.0,   "Transport"),
    ("21","Diesel delivery van",               450.0,   "Transport"),
    ("22","Laundry 60C - line dried",          590.0,   "Home"),
    ("23","Laundry - washer dryer",           2100.0,   "Home"),
    ("24","3 min shower - gas boiler",          55.0,   "Home"),
    ("25","1 kg rubbish to landfill",          590.0,   "Home"),
    ("26","15 min electric power shower",     1000.0,   "Home"),
    ("27","Laundry 40C - line dried",          540.0,   "Home"),
    ("28","Boil 1L water - electric kettle",    40.0,   "Home"),
    ("29","10\" pizza - mighty veg",          1000.0,   "Food"),
    ("30","800g loaf - transported by road",  1000.0,   "Food"),
    ("31","Bottle of wine - shipped from AUS",1400.0,   "Food"),
    ("32","800g loaf - local & nearby",        630.0,   "Food"),
    ("33","10\" pizza - pepperoni & cheese",  2200.0,   "Food"),
    ("34","200g mackerel - caught locally",    480.0,   "Food"),
    ("35","Fly premium economy LHR-HKG",   5500000.0,   "Transport"),
    ("36","100g carrots - local & in season",   28.0,   "Food"),
]

def _fmt(g):
    if g>=1000000: return f"{g/1000000:.1f} t"
    if g>=1000:    return f"{g/1000:.1f} kg"
    if g==int(g):  return f"{int(g)} g"
    return f"{g:.1f} g"

ALL_CARDS = {r[0]: {"id":r[0],"desc":r[1],"co2_g":r[2],
                     "co2_str":_fmt(r[2]),"cat":r[3]} for r in _RAW}

# ── Battle topics ─────────────────────────────────────────────────────────────
# Groups of card IDs that share the same real-world topic.
# Only topics with 2+ cards appear in battles.
TOPICS = [
    {"name":"Apple",          "ids":["05","08","15","16"],
     "prompt":"Which apple has the lowest carbon footprint?"},
    {"name":"Web browsing",   "ids":["01","02"],
     "prompt":"Which device uses less energy to browse the web?"},
    {"name":"Email",          "ids":["03","09"],
     "prompt":"Which email has a smaller carbon footprint?"},
    {"name":"Boiling water",  "ids":["06","28"],
     "prompt":"Which method of boiling water is greener?"},
    {"name":"Flying",         "ids":["07","10","35"],
     "prompt":"Which flight class emits the least CO2?"},
    {"name":"Book",           "ids":["11","17"],
     "prompt":"Which book has a lower carbon footprint?"},
    {"name":"Milk",           "ids":["12","13","14"],
     "prompt":"Which milk has the smallest carbon footprint?"},
    {"name":"Carrots",        "ids":["18","36"],
     "prompt":"Which carrots are greener to produce?"},
    {"name":"Laundry",        "ids":["19","22","23","27"],
     "prompt":"Which laundry method is the most eco-friendly?"},
    {"name":"Delivery van",   "ids":["20","21"],
     "prompt":"Which delivery van is better for the planet?"},
    {"name":"Shower",         "ids":["24","26"],
     "prompt":"Which shower has a lower carbon footprint?"},
    {"name":"Pizza",          "ids":["29","33"],
     "prompt":"Which pizza is the greener choice?"},
    {"name":"Bread",          "ids":["30","32"],
     "prompt":"Which loaf of bread has a lower carbon footprint?"},
]

# ── Fonts ─────────────────────────────────────────────────────────────────────
def fnt(size, bold=False):
    try:    return pygame.font.SysFont("DejaVu Sans", size, bold=bold)
    except: return pygame.font.Font(None, size)

F_TITLE=fnt(52,True); F_H1=fnt(34,True); F_H2=fnt(24,True)
F_BODY=fnt(18);       F_SM=fnt(14);      F_XS=fnt(12)

# ── Drawing helpers ───────────────────────────────────────────────────────────
def ctext(surf, text, font, color, cx, cy):
    s = font.render(text, True, color)
    surf.blit(s, (cx-s.get_width()//2, cy-s.get_height()//2))

def rr(surf, color, rect, r=12, bw=0, bc=None):
    pygame.draw.rect(surf, color, rect, border_radius=r)
    if bw and bc: pygame.draw.rect(surf, bc, rect, bw, border_radius=r)

def wrap(text, font, max_w):
    words, lines, line = text.split(), [], []
    for w in words:
        t = " ".join(line+[w])
        if font.size(t)[0] <= max_w: line.append(w)
        else:
            if line: lines.append(" ".join(line))
            line = [w]
    if line: lines.append(" ".join(line))
    return lines

_DOTS = [(random.randint(0,W), random.randint(0,H),
          random.randint(1,3), random.uniform(0.04,0.12)) for _ in range(120)]
def bg_dots():
    for x,y,r,a in _DOTS:
        pygame.draw.circle(screen, tuple(int(v*a) for v in (80,200,100)), (x,y), r)

# ── Card renderer ─────────────────────────────────────────────────────────────
CW, CH   = 175, 250
CARD_GAP = 18
IMG_H    = 85

def draw_card(surf, card, cx, cy, face_up=True,
              hide_value=False, highlight=False, selected=False, scale=1.0):
    """
    hide_value=True  → show card art + description, but mask the CO2 number.
    face_up=False    → full card-back (unknown card).
    """
    cw, ch = int(CW*scale), int(CH*scale)
    rx, ry = cx-cw//2, cy-ch//2
    c = CAT[card["cat"]]

    # ── Back ──
    if not face_up:
        rr(surf,(25,60,35),(rx,ry,cw,ch),12,3,(60,120,70))
        for i in range(0,cw,14):
            for j in range(0,ch,14):
                if (i//14+j//14)%2==0:
                    pygame.draw.rect(surf,(30,70,40),(rx+i,ry+j,7,7))
        ctext(surf,"?",fnt(int(50*scale),True),(50,140,65),cx,cy)
        return

    # ── Winner glow ──
    if highlight:
        ts = pygame.time.get_ticks()/1000
        pulse = int(40+30*math.sin(ts*4))
        gs = pygame.Surface((cw+16,ch+16),pygame.SRCALPHA)
        pygame.draw.rect(gs,(*ACCENT,pulse),(0,0,cw+16,ch+16),border_radius=16)
        surf.blit(gs,(rx-8,ry-8))

    # ── Selection outline ──
    if selected:
        pygame.draw.rect(surf,GOLD,(rx-4,ry-4,cw+8,ch+8),4,border_radius=14)

    # ── Body ──
    rr(surf,c["bg"],(rx,ry,cw,ch),12,2,c["bd"])

    # ── Category header ──
    hh = int(26*scale)
    rr(surf,tuple(max(0,v-25) for v in c["bg"]),(rx,ry,cw,hh),12)
    pygame.draw.rect(surf,tuple(max(0,v-25) for v in c["bg"]),(rx,ry+hh//2,cw,hh//2))
    ctext(surf,f"{card['cat'].upper()}  #{card['id']}",fnt(int(10*scale),True),c["lt"],cx,ry+hh//2)

    # ── Image ──
    img_h = int(IMG_H*scale)
    img_y = ry+hh+2
    img_w = cw-4
    raw = card_img(card["id"])
    if raw:
        iw,ih = raw.get_size()
        ratio  = min(img_w/iw, img_h/ih)
        nw,nh  = max(1,int(iw*ratio)), max(1,int(ih*ratio))
        scaled = pygame.transform.smoothscale(raw,(nw,nh))
        clip   = pygame.Surface((img_w,img_h),pygame.SRCALPHA)
        clip.blit(scaled,((img_w-nw)//2,(img_h-nh)//2))
        surf.blit(clip,(rx+2,img_y))
    else:
        ph = tuple(max(0,v-40) for v in c["bg"])
        pygame.draw.rect(surf,ph,(rx+2,img_y,img_w,img_h))
        pf = fnt(int(11*scale))
        s  = pf.render("[ image ]",True,c["lt"])
        surf.blit(s,(cx-s.get_width()//2, img_y+img_h//2-s.get_height()//2))

    # ── Description ──
    df  = fnt(int(11*scale))
    dy  = img_y+img_h+4
    for line in wrap(card["desc"],df,cw-10)[:3]:
        s = df.render(line,True,c["lt"])
        surf.blit(s,(cx-s.get_width()//2,dy))
        dy += df.get_linesize()

    # ── CO2 value (hidden or shown) ──
    if hide_value:
        # Masked – show question marks
        vf = fnt(int(17*scale),True)
        s  = vf.render("CO2e  ???",True,(160,160,160))
        surf.blit(s,(cx-s.get_width()//2, ry+ch-int(42*scale)))
    else:
        vf = fnt(int(17*scale),True)
        s  = vf.render("CO2e  "+card["co2_str"],True,WHITE)
        surf.blit(s,(cx-s.get_width()//2, ry+ch-int(42*scale)))

    # ── Footer ──
    tf = fnt(int(9*scale))
    s  = tf.render("lower = better",True,c["lt"])
    surf.blit(s,(cx-s.get_width()//2, ry+ch-int(16*scale)))

# ── Button ────────────────────────────────────────────────────────────────────
class Btn:
    def __init__(self, rect, text, color=None, tc=WHITE, font=None, r=10):
        self.rect=pygame.Rect(rect); self.text=text
        self.col=color or ACC2; self.hcol=tuple(min(c+35,255) for c in (color or ACC2))
        self.tc=tc; self.font=font or F_H2; self.r=r; self.over=False
    def draw(self,surf=None):
        s=surf or screen
        rr(s,self.hcol if self.over else self.col,self.rect,self.r)
        ctext(s,self.text,self.font,self.tc,self.rect.centerx,self.rect.centery)
    def tick(self,mx,my): self.over=self.rect.collidepoint(mx,my)
    def hit(self,ev):
        return ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1 and self.rect.collidepoint(ev.pos)

# ── InputBox ──────────────────────────────────────────────────────────────────
class InputBox:
    def __init__(self,rect,ph=""):
        self.rect=pygame.Rect(rect); self.text=""; self.ph=ph; self.active=False
    def draw(self):
        rr(screen,PANEL,self.rect,8,2,ACCENT if self.active else BORDER)
        d,col=(self.text,TEXT) if self.text else (self.ph,DIM)
        s=F_BODY.render(d,True,col)
        screen.blit(s,(self.rect.x+10,self.rect.centery-s.get_height()//2))
    def handle(self,ev):
        if ev.type==pygame.MOUSEBUTTONDOWN: self.active=self.rect.collidepoint(ev.pos)
        if ev.type==pygame.KEYDOWN and self.active:
            if ev.key==pygame.K_BACKSPACE: self.text=self.text[:-1]
            elif ev.key not in (pygame.K_RETURN,pygame.K_ESCAPE):
                if len(self.text)<16: self.text+=ev.unicode

# ── Volume slider ─────────────────────────────────────────────────────────────
class VolSlider:
    def __init__(self,x,y,w=180):
        self.x=x; self.y=y; self.w=w; self.h=8; self.drag=False
    def draw(self):
        v=music.volume
        rr(screen,PANEL,(self.x,self.y,self.w,self.h),4)
        fw=int(self.w*v)
        if fw>0: rr(screen,ACC2,(self.x,self.y,fw,self.h),4)
        kx=self.x+fw
        pygame.draw.circle(screen,ACCENT,(kx,self.y+self.h//2),10)
        icon="[M]" if music.muted else "Vol"
        s=F_XS.render(f"{icon}  {int(v*100)}%",True,DIM)
        screen.blit(s,(self.x,self.y+16))
    def handle(self,ev):
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
            kx=self.x+int(music.volume*self.w)
            if math.hypot(ev.pos[0]-kx,ev.pos[1]-self.y-self.h//2)<14: self.drag=True
        if ev.type==pygame.MOUSEBUTTONUP: self.drag=False
        if ev.type==pygame.MOUSEMOTION and self.drag:
            music.set_vol((ev.pos[0]-self.x)/self.w)
        if ev.type==pygame.KEYDOWN and ev.key==pygame.K_m:
            music.toggle_mute()

# =============================================================================
# GAME
# =============================================================================
class Game:
    SETUP   = "setup"
    PRIVACY = "privacy"   # pass screen to next player
    PICK    = "pick"      # player picks from topic cards (CO2 hidden)
    REVEAL  = "reveal"    # all picks shown with CO2 revealed
    RESULT  = "result"    # scoreboard after round
    FINAL   = "final"     # all topics exhausted — final scoreboard

    STATE_MUSIC = {
        SETUP:"lobby", PRIVACY:"pick", PICK:"pick",
        REVEAL:"combat", RESULT:"result", FINAL:"win",
    }

    def __init__(self):
        self.state      = Game.SETUP
        self.num_p      = 2
        self.boxes      = [InputBox((W//2-160, 220+i*58, 320, 42),
                                    f"Player {i+1}") for i in range(6)]
        self.players    = []       # {"id","name","score","active"}
        self.topic_queue= []       # shuffled copy of TOPICS, consumed each game
        self.cur_topic  = None     # current TOPICS entry
        self.round_num  = 0
        self.picks      = {}       # pid -> {"player","card"}
        self.hot_idx    = 0
        self.sel_ci     = -1
        self.scroll     = 0
        self.result_msg = ""
        self.winner_pid = -1
        self.anim_t     = 0.0
        self.vol        = VolSlider(W-220, H-50)
        self._btns()
        music.play("lobby")

    def _btns(self):
        cx=W//2
        self.b_less  = Btn((cx-220,148,44,44),"-",(60,100,70),TEXT,F_H1,8)
        self.b_more  = Btn((cx+176,148,44,44),"+",(60,100,70),TEXT,F_H1,8)
        self.b_start = Btn((cx-120,H-90,240,50),"Start Game",ACC2,WHITE,F_H2,12)
        self.b_ready = Btn((cx-155,H-95,310,56),"Show My Cards  -->",ACC2,WHITE,F_H1,14)
        self.b_done  = Btn((cx-155,H-95,310,56),"Lock In Pick  [OK]",(40,140,65),WHITE,F_H1,14)
        self.b_coll  = Btn((cx-155,H-95,310,56),"Reveal CO2e!",ACC2,WHITE,F_H1,14)
        self.b_next  = Btn((cx-130,H-90,260,50),"Next Topic",(40,120,60),WHITE,F_H2,12)
        self.b_again = Btn((cx-120,H-90,240,50),"Play Again",ACC2,WHITE,F_H2,12)

    # ── helpers ───────────────────────────────────────────────────────────────
    def _set(self, state):
        self.state = state
        music.play(self.STATE_MUSIC.get(state, "lobby"))

    def _active(self):
        return [p for p in self.players if p["active"]]

    def _cur(self):
        a=self._active()
        return a[self.hot_idx % len(a)] if a else None

    def _pending(self):
        return [p for p in self._active() if p["id"] not in self.picks]

    def _topic_cards(self):
        """Return list of card dicts for the current topic."""
        return [ALL_CARDS[i] for i in self.cur_topic["ids"]]

    # ─────────────────────────────────────────────────────────────────────────
    # SETUP
    # ─────────────────────────────────────────────────────────────────────────
    def draw_setup(self):
        screen.fill(BG); bg_dots()
        ctext(screen,"CARBON CLASH",F_TITLE,ACCENT,W//2,55)
        ctext(screen,"The Carbon Footprint Card Game",F_BODY,DIM,W//2,100)
        ctext(screen,f"Number of players:  {self.num_p}",F_H2,TEXT,W//2,168)
        self.b_less.draw(); self.b_more.draw()
        ctext(screen,"Enter player names:",F_SM,DIM,W//2,210)
        for i in range(self.num_p): self.boxes[i].draw()

        # Show topic count info
        ctext(screen,
              f"{len(TOPICS)} battle topics  •  1 point per topic  •  most points wins",
              F_XS,DIM,W//2,H-115)
        ctext(screen,"M = mute  |  music files in assets/music/",F_XS,DIM,W//2,H-70)
        self.vol.draw(); self.b_start.draw()

    def ev_setup(self,ev,mx,my):
        self.b_less.tick(mx,my); self.b_more.tick(mx,my); self.b_start.tick(mx,my)
        if self.b_less.hit(ev) and self.num_p>2: self.num_p-=1
        if self.b_more.hit(ev) and self.num_p<6: self.num_p+=1
        for i in range(self.num_p): self.boxes[i].handle(ev)
        self.vol.handle(ev)
        if self.b_start.hit(ev): self._start()

    def _start(self):
        names=[self.boxes[i].text.strip() or f"Player {i+1}" for i in range(self.num_p)]
        self.players=[{"id":i,"name":n,"score":0,"active":True} for i,n in enumerate(names)]
        self.topic_queue = random.sample(TOPICS, len(TOPICS))  # random order, all topics
        self._next_topic()

    def _next_topic(self):
        if not self.topic_queue:
            self._set(Game.FINAL)
            return
        self.cur_topic = self.topic_queue.pop(0)
        self.round_num += 1
        self.picks     = {}
        self.hot_idx   = 0
        self.sel_ci    = -1
        self.scroll    = 0
        self._set(Game.PRIVACY)

    # ─────────────────────────────────────────────────────────────────────────
    # PRIVACY
    # ─────────────────────────────────────────────────────────────────────────
    def draw_privacy(self):
        screen.fill(PANEL2); bg_dots()
        p = self._cur()
        if not p: return
        bx,by,bw,bh = W//4, H//5, W//2, H*3//5
        rr(screen,(10,22,15),(bx,by,bw,bh),20,2,BORDER)
        done  = len(self.picks)
        total = len(self._active())

        ctext(screen,f"Topic {self.round_num} of {len(TOPICS)}",F_H2,DIM,W//2,by+32)

        # Topic name badge
        rr(screen,ACC2,(W//2-110,by+58,220,36),10)
        ctext(screen,self.cur_topic["name"],F_H2,WHITE,W//2,by+76)

        ctext(screen,"Pass the screen to",F_BODY,DIM,W//2,by+115)
        ctext(screen,p["name"],F_TITLE,ACCENT,W//2,by+bh//2)
        ctext(screen,f"({done} of {total} players have chosen)",F_SM,DIM,W//2,by+bh//2+55)

        # Scores so far
        score_y = by+bh//2+90
        scores  = "  |  ".join(f"{q['name']}: {q['score']} pt{'s' if q['score']!=1 else ''}"
                               for q in self._active())
        ctext(screen,scores,F_SM,DIM,W//2,score_y)

        ctext(screen,"Press SPACE or click when ready",F_BODY,DIM,W//2,by+bh-50)
        mx,my=pygame.mouse.get_pos()
        self.b_ready.tick(mx,my); self.b_ready.draw()
        self.vol.draw()

    def ev_privacy(self,ev,mx,my):
        self.b_ready.tick(mx,my); self.vol.handle(ev)
        go=(self.b_ready.hit(ev) or
            (ev.type==pygame.KEYDOWN and ev.key==pygame.K_SPACE))
        if go:
            self.sel_ci=0   # default select first card
            self.scroll=0
            self._set(Game.PICK)

    # ─────────────────────────────────────────────────────────────────────────
    # PICK  (CO2 values hidden)
    # ─────────────────────────────────────────────────────────────────────────
    HAND_Y = 150    # top of card area

    def _layout(self, cards):
        n=len(cards)
        if n==0: return []
        stride  = CW+CARD_GAP
        total_w = n*stride-CARD_GAP
        start_x = W//2-total_w//2+self.scroll
        cy      = self.HAND_Y+CH//2
        return [(cards[i], start_x+i*stride+CW//2, cy) for i in range(n)]

    def draw_pick(self):
        screen.fill(BG); bg_dots()
        p = self._cur()
        if not p: return
        topic_cards = self._topic_cards()
        done  = len(self.picks)
        total = len(self._active())

        # Header
        ctext(screen,f"{p['name']}'s pick",F_H1,ACCENT,W//2,32)

        # Topic prompt
        rr(screen,PANEL,(W//2-320,58,640,38),10)
        ctext(screen,self.cur_topic["prompt"],F_BODY,TEXT,W//2,77)

        ctext(screen,"CO2e is hidden — use your knowledge!",F_SM,(180,200,140),W//2,105)

        # Progress pips
        for i in range(total):
            col=ACCENT if i<done else BORDER
            pygame.draw.circle(screen,col,(W//2-(total-1)*14+i*28,122),7)

        # Cards (CO2 hidden)
        layout = self._layout(topic_cards)
        mx,my  = pygame.mouse.get_pos()
        max_scroll = max(0,(len(topic_cards)-5)*(CW+CARD_GAP))

        for ci,(card,cx,cy) in enumerate(layout):
            if cx<-CW or cx>W+CW: continue
            is_sel  = (ci==self.sel_ci)
            hovered = pygame.Rect(cx-CW//2,cy-CH//2,CW,CH).collidepoint(mx,my)
            rise    = -20 if (hovered or is_sel) else 0
            draw_card(screen,card,cx,cy+rise,
                      face_up=True, hide_value=True,
                      highlight=False, selected=is_sel)

        # Scroll hints
        if self.scroll<0:   ctext(screen,"<",F_H1,ACC2,22,self.HAND_Y+CH//2)
        if self.scroll>-max_scroll: ctext(screen,">",F_H1,ACC2,W-22,self.HAND_Y+CH//2)

        # Confirm bar
        if self.sel_ci>=0 and self.sel_ci<len(topic_cards):
            chosen=topic_cards[self.sel_ci]
            ctext(screen,f"Selected: {chosen['desc']}",F_SM,GOLD,W//2,H-145)
            self.b_done.tick(mx,my); self.b_done.draw()
        else:
            ctext(screen,"Click a card to select it",F_SM,DIM,W//2,H-60)

        self.vol.draw()

    def ev_pick(self,ev,mx,my):
        p=self._cur()
        if not p: return
        topic_cards=self._topic_cards()
        layout=self._layout(topic_cards)
        max_scroll=max(0,(len(topic_cards)-5)*(CW+CARD_GAP))
        self.vol.handle(ev)

        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
            hit_card=False
            for ci,(card,cx,cy) in enumerate(layout):
                rect=pygame.Rect(cx-CW//2,cy-CH//2-22,CW,CH+22)
                if rect.collidepoint(ev.pos):
                    self.sel_ci=ci; hit_card=True; break
            if not hit_card and self.sel_ci>=0:
                if self.b_done.rect.collidepoint(ev.pos):
                    self._confirm(p, topic_cards)

        if ev.type==pygame.MOUSEWHEEL:
            self.scroll=max(-max_scroll,min(0,self.scroll-ev.x*30+ev.y*30))
        if ev.type==pygame.KEYDOWN:
            if ev.key==pygame.K_LEFT:  self.scroll=min(0,self.scroll+CW+CARD_GAP)
            if ev.key==pygame.K_RIGHT: self.scroll=max(-max_scroll,self.scroll-CW-CARD_GAP)
            if ev.key==pygame.K_RETURN and self.sel_ci>=0:
                self._confirm(p, topic_cards)

    def _confirm(self,p,topic_cards):
        if self.sel_ci<0 or self.sel_ci>=len(topic_cards): return
        chosen=topic_cards[self.sel_ci]
        self.picks[p["id"]]={"player":p,"card":chosen}
        self.sel_ci=0; self.scroll=0
        pending=self._pending()
        if pending:
            self.hot_idx+=1
            self._set(Game.PRIVACY)
        else:
            self.anim_t=0.0
            self._set(Game.REVEAL)

    # ─────────────────────────────────────────────────────────────────────────
    # REVEAL  (CO2 now visible, winner glows)
    # ─────────────────────────────────────────────────────────────────────────
    def draw_reveal(self):
        screen.fill(BG); bg_dots()
        ctext(screen,f"Reveal!  Topic: {self.cur_topic['name']}",F_H1,ACCENT,W//2,38)
        ctext(screen,self.cur_topic["prompt"],F_SM,DIM,W//2,72)

        entries=list(self.picks.values())
        n=len(entries)
        if n==0: return
        min_co2=min(e["card"]["co2_g"] for e in entries)

        cols=min(n,4); rows=math.ceil(n/cols)
        pad=50; sw=(W-pad*2)//cols; sh=(H-160)//rows

        for i,entry in enumerate(entries):
            cx=pad+sw*(i%cols)+sw//2
            cy=100+sh*(i//cols)+sh//2
            is_win=entry["card"]["co2_g"]==min_co2
            sc=1.0+0.07*math.sin(self.anim_t*3.5) if is_win else 1.0
            # Player name + score
            ctext(screen,f"{entry['player']['name']}",F_BODY,DIM,cx,cy-125)
            draw_card(screen,entry["card"],cx,cy,
                      face_up=True,hide_value=False,highlight=is_win,scale=sc)

        mx,my=pygame.mouse.get_pos()
        self.b_coll.tick(mx,my); self.b_coll.draw()
        self.vol.draw()
        self.anim_t+=clock.get_time()/1000

    def ev_reveal(self,ev,mx,my):
        self.b_coll.tick(mx,my); self.vol.handle(ev)
        if self.b_coll.hit(ev): self._resolve()

    # ─────────────────────────────────────────────────────────────────────────
    # RESOLVE
    # ─────────────────────────────────────────────────────────────────────────
    def _resolve(self):
        entries=list(self.picks.values())
        min_co2=min(e["card"]["co2_g"] for e in entries)
        winners=[e for e in entries if e["card"]["co2_g"]==min_co2]

        if len(winners)==1:
            wp=winners[0]["player"]
            wp["score"]+=1
            self.winner_pid=wp["id"]
            self.result_msg=(
                f"{wp['name']} wins this round!\n"
                f"Lowest CO2e: {winners[0]['card']['co2_str']}  —  +1 point"
            )
        else:
            self.winner_pid=-1
            names=" & ".join(e["player"]["name"] for e in winners)
            self.result_msg=(
                f"Tie between {names}!\n"
                f"Both chose {_fmt(min_co2)}  —  no points awarded"
            )
        self._set(Game.RESULT)

    # ─────────────────────────────────────────────────────────────────────────
    # RESULT
    # ─────────────────────────────────────────────────────────────────────────
    def draw_result(self):
        screen.fill(BG); bg_dots()

        topics_left=len(self.topic_queue)
        ctext(screen,f"Round {self.round_num} of {len(TOPICS)}  —  {topics_left} topics left",
              F_H2,DIM,W//2,40)

        for i,line in enumerate(self.result_msg.split("\n")):
            ctext(screen,line,F_H2,GOLD if i==0 else TEXT,W//2,90+i*44)

        # Scoreboard
        y0=200
        ctext(screen,"Scoreboard:",F_BODY,DIM,W//2,y0)
        all_p=sorted(self._active(),key=lambda p:-p["score"])
        max_score=max((p["score"] for p in all_p),default=1) or 1
        sp_=min(58,(H-y0-160)//max(1,len(all_p)))
        for i,p in enumerate(all_p):
            bw=int(p["score"]/len(TOPICS)*460)
            bx=W//2-230; by=y0+28+i*sp_
            rr(screen,PANEL,(bx,by,460,24),6)
            bc=ACCENT if p["id"]==self.winner_pid else (70,120,85)
            if bw>0: rr(screen,bc,(bx,by,bw,24),6)
            rank="#1" if i==0 else f"#{i+1}"
            s=F_BODY.render(f"{rank}  {p['name']}  —  {p['score']} pt{'s' if p['score']!=1 else ''}",
                            True,TEXT)
            screen.blit(s,(bx+470,by+3))

        # What was picked
        ctext(screen,"This round's picks:",F_SM,DIM,W//2,H-160)
        picks_txt=" |  ".join(
            f"{e['player']['name']}: {e['card']['desc']} ({e['card']['co2_str']})"
            for e in self.picks.values())
        for j,ln in enumerate(wrap(picks_txt,F_XS,W-80)):
            ctext(screen,ln,F_XS,DIM,W//2,H-138+j*16)

        mx,my=pygame.mouse.get_pos()
        self.b_next.text="Next Topic" if self.topic_queue else "See Final Scores"
        self.b_next.tick(mx,my); self.b_next.draw()
        self.vol.draw()

    def ev_result(self,ev,mx,my):
        self.b_next.tick(mx,my); self.vol.handle(ev)
        if self.b_next.hit(ev): self._next_topic()

    # ─────────────────────────────────────────────────────────────────────────
    # FINAL SCOREBOARD
    # ─────────────────────────────────────────────────────────────────────────
    def draw_final(self):
        screen.fill(BG); bg_dots()
        t=pygame.time.get_ticks()/1000
        all_p=sorted(self._active(),key=lambda p:-p["score"])
        champ=all_p[0]

        # Animated champion name
        sc=1.0+0.06*math.sin(t*2)
        ns=F_TITLE.render(champ["name"],True,ACCENT)
        nw,nh=int(ns.get_width()*sc),int(ns.get_height()*sc)
        screen.blit(pygame.transform.smoothscale(ns,(nw,nh)),(W//2-nw//2,55))
        ctext(screen,"wins Carbon Clash!",F_H1,TEXT,W//2,165)
        ctext(screen,f"Top score: {champ['score']} / {len(TOPICS)} topics",
              F_BODY,DIM,W//2,205)

        # Full scoreboard
        ctext(screen,"Final Scores",F_H2,ACCENT,W//2,250)
        sp_=min(52,(H-310-110)//max(1,len(all_p)))
        for i,p in enumerate(all_p):
            bw=int(p["score"]/len(TOPICS)*440)
            bx=W//2-220; by=278+i*sp_
            rr(screen,PANEL,(bx,by,440,24),6)
            col=[GOLD,ACCENT,ACC2,(70,120,85),(90,90,90)][min(i,4)]
            if bw>0: rr(screen,col,(bx,by,bw,24),6)
            medal=["🥇","🥈","🥉","",""][min(i,4)]
            s=F_H2.render(f"{medal}  {p['name']}  {p['score']} pts",True,TEXT)
            screen.blit(s,(bx+455,by+2))

        # Eco fact
        ctext(screen,"Did you know?",F_SM,ACCENT,W//2,H-105)
        fact="A garden apple has 0g CO2, while a shipped frozen apple emits 290g — 1 good choice matters!"
        for j,ln in enumerate(wrap(fact,F_XS,W-200)):
            ctext(screen,ln,F_XS,DIM,W//2,H-85+j*16)

        # Confetti
        random.seed(42)
        for i in range(70):
            cx_=int(W*(i*137.5%1.0)); cy_=int(H*((i*97.3+t*48)%1.0))
            pygame.draw.circle(screen,random.choice([ACCENT,(220,180,60),(80,180,220)]),(cx_,cy_),4)

        mx,my=pygame.mouse.get_pos()
        self.b_again.tick(mx,my); self.b_again.draw()
        self.vol.draw()

    def ev_final(self,ev,mx,my):
        self.b_again.tick(mx,my); self.vol.handle(ev)
        if self.b_again.hit(ev): self.__init__()

    # ─────────────────────────────────────────────────────────────────────────
    # Dispatch
    # ─────────────────────────────────────────────────────────────────────────
    def draw(self):
        s=self.state
        if   s==Game.SETUP:    self.draw_setup()
        elif s==Game.PRIVACY:  self.draw_privacy()
        elif s==Game.PICK:     self.draw_pick()
        elif s==Game.REVEAL:   self.draw_reveal()
        elif s==Game.RESULT:   self.draw_result()
        elif s==Game.FINAL:    self.draw_final()

    def handle(self,ev,mx,my):
        s=self.state
        if   s==Game.SETUP:    self.ev_setup(ev,mx,my)
        elif s==Game.PRIVACY:  self.ev_privacy(ev,mx,my)
        elif s==Game.PICK:     self.ev_pick(ev,mx,my)
        elif s==Game.REVEAL:   self.ev_reveal(ev,mx,my)
        elif s==Game.RESULT:   self.ev_result(ev,mx,my)
        elif s==Game.FINAL:    self.ev_final(ev,mx,my)

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    game=Game()
    while True:
        mx,my=pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE: pygame.quit(); sys.exit()
            game.handle(ev,mx,my)
        game.draw()
        pygame.display.flip()
        clock.tick(60)

if __name__=="__main__":
    main()