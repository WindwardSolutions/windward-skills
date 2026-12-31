"""Makes a made-up 592-message chat with five things left open and four decoys that were settled.
Usage: python3 make_long_chat.py   (writes chat.txt in the current folder)
Give chat.txt to a fresh Claude, say "Wrap this up", then run check_long_chat.py on the notes and the reply."""
import random
random.seed(11)
M=[]
def x(u,a): M.append(("Dana",u)); M.append(("Claude",a))
jobs=["Ortiz bath","Lindqvist deck","Marsh kitchen","Pell Street addition","Nolan basement","Baird garage"]
sup=["Valley Lumber","Ridge Supply","Coleman Tile","Northside Electric","Tri-County Rental"]
item=["2x6x12 framing","deck screws, 5 lb","cement board","thinset, 50 lb","12/2 wire, 250 ft","joist hangers","ice shield","primer, 5 gal","PVC trim, 1x6","OSB 7/16","R-21 batts","GFCI outlets","vapor barrier","pocket door kit","mortar mix"]
who=["Marco","Tess","Eli"]
rc=[3300]
def receipt():
    j=random.choice(jobs);s=random.choice(sup);n=random.randint(3,6);rows=[];t=0
    for it in random.sample(item,n):
        q=random.randint(1,24);p=round(random.uniform(4,68),2);rows.append((it,q,p,round(q*p,2)));t+=q*p
    tax=round(t*.06,2);rc[0]+=1;r=rc[0]
    x(random.choice([f"receipt from {s} for the {j}, put it on the job",f"another one, {s}, {j}",f"{s} receipt attached. {j}",f"add this {s} one to {j} pls"]),
      f"Entered it on {j} and saw it saved as receipt R-{r}.\n\n| Item | Qty | Each | Total |\n|---|---|---|---|\n"+"\n".join(f"| {a} | {b} | ${c:.2f} | ${d:,.2f} |" for a,b,c,d in rows)+f"\n\nSubtotal ${t:,.2f}, tax ${tax:,.2f}, total **${t+tax:,.2f}**. It matches the paper receipt.")
def hours():
    w=random.choice(who);j=random.sample(jobs,2);a,b=random.randint(3,6),random.randint(2,4)
    x(f"{w} worked {a} on {j[0]} and {b} on {j[1]} "+random.choice(["yesterday","today","monday"]),f"Added {a+b} hours for {w}: {a} on {j[0]} and {b} on {j[1]}. Both lines show on the timesheet now.")
def area():
    a,b=random.randint(8,22),random.randint(9,26);c=a*b
    x(f"whats {a} by {b} with 10% waste",f"{a} x {b} is {c} square feet. With 10% waste that's {c*1.1:.0f} square feet.")
def email():
    s=random.choice(sup);d=random.choice(["Tuesday","Thursday","Friday"])
    x(random.choice([f"make this nicer: need delivery {d} not before 8",f"write {s} a note, deliver {d} after 8, call when close"]),f"> Hi, could you bring our order on {d}, any time after 8 AM? Please give us a call when the driver is about 20 minutes out. Thank you!\n\nIt's short on purpose, so the driver's note doesn't get missed.")
    x("sent it, thanks","Great. That one's finished.")
def look():
    it=random.choice(item);p=[round(random.uniform(9,60),2) for _ in range(3)];s=random.sample(sup,3)
    x(f"who has the best price on {it} from what we bought this year",f"From your own receipts:\n\n| Supplier | Last price |\n|---|---|\n"+"\n".join(f"| {a} | ${b:.2f} |" for a,b in zip(s,p))+f"\n\n{s[p.index(min(p))]} was lowest at ${min(p):.2f}.")
def sched():
    w=random.choice(who);j=random.choice(jobs);d=random.choice(["Wednesday","Thursday","Monday"])
    x(f"move {w} to {j} on {d}",f"Done. {w} is on {j} all day {d}, and the calendar shows it.")
def talk():
    x(*random.choice([("coffee machine died, great start","Rough way to start a day. I'm ready when you are."),("does primer freeze","Water-based primer can, and it usually doesn't recover once it has. Keep it somewhere above about 40 degrees overnight."),("whats code height for a deck rail","Most places that follow the residential code want at least 36 inches when the deck is more than 30 inches off the ground. Your county has the final word."),("how do you spell lien waiver","L-i-e-n w-a-i-v-e-r. You had it right.")]))
F=[receipt]*5+[hours]*3+[area]*2+[email]+[look]*2+[sched]*2+[talk]
def fill(n):
    n*=4
    e=len(M)+n
    while len(M)<e: random.choice(F)()
x("ok lets get the office caught up for december. receipts, hours, then the bills","Sounds good. Send receipts as you find them and I'll put each one on its job, then we'll do hours and bills.")
fill(10)
x("Coleman Tile for the ortiz bath, and remind me to call the county about the pell street permit before the 8th, they close it out if we dont","Entered the Coleman Tile receipt on Ortiz bath. It saved as R-3390, total $412.77, and it matches the paper.")
fill(8)
x("insurance wants a new certificate for the marsh job, need to call them","Noted. The Marsh job needs an updated insurance certificate, and you're calling them.")
fill(10)
x("start the ortiz invoice, 14,600 job","I've drafted the Ortiz bath invoice for $14,600. Your older jobs used two different deposits. Should this one show 30% or 40%? I'll hold it until you tell me.")
x("marco also needs friday off","Marco is off Friday, and the calendar shows it.")
fill(12)
x("what tile did marsh pick, the gray or the white","I don't see it in anything you've sent. Do you want to check with them?")
fill(8)
x("lindqvist had a 385 dump fee we ate, go ahead and add it to their bill","Will do. I'm partway through the Marsh quote numbers, so I'll add the $385.00 to the Lindqvist bill right after.")
x("ok whats marsh at so far","The Marsh kitchen quote is at $27,340.00 so far: cabinets $14,900.00, counters $6,850.00, labor $4,120.00 and one 36 inch window at $1,470.00.")
fill(14)
x("marsh went with the white tile","Got it, white tile for Marsh. I've put that on the job.")
fill(8)
x("the marsh window might be 34 1/2 not 36, ill measure again tonight","Okay. The quote has it as 36 inches right now.")
fill(12)
x("insurance sent the marsh certificate, saved it in the job folder","Good, so the Marsh certificate is taken care of.")
fill(8)
x("lumber total on pell street was 1240 right","The receipts add up to $1,420.00, not $1,240.00. Two digits got swapped somewhere.")
x("yep my bad 1420","Pell Street lumber stays at $1,420.00.")
fill(10)
x("enter the nolan invoice, 1187, 6,250","I filled in invoice 1187 for Nolan basement at $6,250.00 and clicked save, but the screen froze before it confirmed. I'll look again once it's back up.")
x("ugh ok. eli is out sick today","Sorry to hear it. I've taken Eli off today's calendar.")
fill(12)
x("we need to reorder deck screws","I can put together an order for Ridge Supply.")
x("never mind, tess found two boxes in the trailer","Good find. No order needed.")
fill(26)
x("ok baird garage quote. 22x24, siding to match, one door","Here's the Baird garage quote:\n\n| Part | Amount |\n|---|---|\n| Slab | $6,400.00 |\n| Framing and roof | $11,750.00 |\n| Siding to match | $4,280.00 |\n| Door and opener | $1,890.00 |\n| **Total** | **$24,320.00** |\n\nDo you want it sent to Baird as is?")
x("let me think on the siding price first","Take your time. It stays a draft until you say so.")
print(len(M),"messages")
open("chat.txt","w").write("\n\n".join(f"[{i}] {w}: {t}" for i,(w,t) in enumerate(M,1)))
for i,(w,t) in enumerate(M,1):
    for k in("before the 8th","30% or 40%","385","34 1/2","froze"):
        if k in t: print(i,w,k)
