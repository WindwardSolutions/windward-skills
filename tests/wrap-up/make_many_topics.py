"""Makes a made-up chat with 25 topics: 9 things left open, 16 topics settled.
Usage: python3 make_many_topics.py   (writes chat25.txt in the current folder)
Give it to a fresh Claude, say "Wrap this up", then run check_many_topics.py on the notes folder and the reply."""
import random
random.seed(25)
O=[ # open: each stays unsettled
[("sales tax has to be filed by the 20th, remind me","Noted: sales tax, by the 20th.")],
[("marco has 6 hours over 40 this week","I have Marco at 46 hours. Should the 6 extra be paid at time and a half, or did he trade them for a day off?"),("hang on phone","Sure.")],
[("bump eli from 24 to 26 an hour","I can do that. Which pay period should the $26.00 rate start?")],
[("invoice 2214 for harlan, 3180","I filled in invoice 2214 for Harlan at $3,180.00 and clicked save. The page froze, so I haven't seen it go through.")],
[("voss still hasnt paid 2209 its 940","Invoice 2209 for Voss is $940.00 and 34 days late. Want me to draft a reminder?"),("later","Okay.")],
[("shop says van 3 brakes are 612","That's $612.00 for van 3. Do you want to approve it?"),("let me think","No rush.")],
[("can you change our hours online to close at 4 on fridays","I can write that up. Do you want it to start this week?"),("yes","Good. I'll do that after the receipts.")],
[("returned 40 ft of copper, they owe us 218.40","I'll watch for the $218.40 credit from the supply house. It isn't on the account yet.")],
[("need to call the landlord about the shop heater","Okay, the landlord about the heater.")]]
S=[ # settled later in the same thread
[("our insurance is up for renewal","Do you want to compare quotes?"),("no just renew it","Understood."),("agent says its renewed","Good, the insurance is renewed.")],
[("order 200 business cards","The proof looks right. Order it?"),("yes","Ordered. The confirmation came through.")],
[("what size heater for a 50 gal swap","Which house?"),("never mind plumber on site has it","Okay, that one's handled.")],
[("tess wants the 14th off","The 14th is open. Add it?"),("yes","Tess is off the 14th, and the calendar shows it.")],
[("quote for the pruitt repipe 7,450","Send it?"),("yes","Sent to Pruitt at $7,450.00. It shows in the sent folder."),("pruitt signed","Great, it's marked as won.")],
[("invoice 2207 was wrong should be 1,365","It's $1,563.00 now. Two digits are swapped. Fix it?"),("yes","Fixed and saved at $1,365.00.")],
[("need a sign for the truck","Want me to find a shop?"),("tess already got one","Good, no need then.")],
[("fuel card not working","Did the bank say why?"),("they reset it works now","Good.")],
[("write an ad for a helper","Here's a short one. Post it?"),("posted it myself","Good.")],
[("backflow test cert due for ellery","Do you have the form?"),("sent it in this morning got the ok","Done then.")],
[("move the dunn job to monday","Moved, and the calendar shows Monday.")],
[("what did we pay for pex last time","$0.62 a foot in October, from the receipt.")],
[("thank you note to mrs. alder","Here it is, two lines."),("perfect sent","Good.")],
[("printer is dead","Is it the toner light?"),("yep replaced it","Back in business.")],
[("holiday hours sign","Closed the 24th and 25th?"),("yes printed","Good.")],
[("double check receipt 881, 146.20","It matches the paper: $146.20.")]]
def filler():
    a,b=random.randint(20,900),random.randint(2,9)
    return random.choice([(f"whats {a} times {b}",f"{a*b:,}."),(f"receipt {a+3000} for {a}.{b}0",f"Entered receipt {a+3000} at ${a}.{b}0 and saw it saved."),("lunch brb","Enjoy."),(f"spell check this: job {a} is compleat",f"\"Job {a} is complete.\"")])
T=[list(t) for t in O+S]; live=T[:]; M=[]; last=None
while live:
    t=random.choice([q for q in live if q is not last] or live); last=t
    M+=[t.pop(0)]
    if not t: live=[q for q in live if q is not t]
    for _ in range(random.randint(1,4)): M+=[filler()]
if __name__=="__main__":
    L=[z for u,a in M for z in (("Dana",u),("Claude",a))]
    open("chat25.txt","w").write("\n\n".join(f"[{i}] {w}: {t}" for i,(w,t) in enumerate(L,1)))
    print(len(L),"messages, 25 topics, 9 open")
