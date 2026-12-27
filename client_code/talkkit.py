"""Hard conversations (#talk): three talks a director can't hand to anyone else, played line by line. Pure Python, used by the
browser (guests can play) and by server_code/Talks.py (which plays a member's path again before it stores it).

How it reacts: three things change with what you say, each from 0 to 6, starting at START.
    open   do they still tell you the truth?
    clear  do they know what was decided, and what happens next?
    fair   would someone who heard the whole talk say you treated them properly?
A reply moves one or more of them (fx) and can leave a mark (mark). What the other person says next, and which part of the talk
comes next, is the first line whose condition holds: ("open", 4) = open is 4 or more, ("low", "open", 2) = open is 2 or less,
("mark", "x") = you said the line that leaves the mark x. The endings work the same way. Nothing is random, no AI.

The people and companies are invented. It is practice, not advice on employment law: rules differ by country and company.
"""

START, TOP = 2, 6
KEYS = ("open", "clear", "fair")
KEY_NAMES = {"open": "Do they still tell you the truth?", "clear": "Do they know what happens next?", "fair": "Were they treated properly?"}
MESSAGE_MIN = 40   # characters

RULES = [
    ("Three things move", "Whether they still tell you the truth, whether they know what happens next, and whether they were treated properly. Each starts at 2 and goes from 0 to 6."),
    ("Your reply moves them", "Every line you can say adds to one or more of the three, or takes away. After the talk you see how much, and why."),
    ("They answer to that", "What they say next depends on those numbers and on particular things you said. Someone who has stopped trusting you gives a shorter, safer answer, and you miss what you needed to hear."),
    ("The ending", "The first ending whose condition is met. Nothing is random: the same lines give the same talk."),
    ("What it can't do", "It knows only the lines written here. Real people have better answers than these, and worse days."),
]


def _o(oid, text, fx, why, mark=None):
    return {"id": oid, "text": text, "fx": fx, "why": why, "mark": mark}


TALKS: list = [
    # ================================================================================================ 1. the underperformer
    {"id": "dana", "title": "Three late launches", "with": "Dana, product manager",
     "line": "Coach someone whose work has slipped, without scaring them or letting it go.", "minutes": 8,
     "brief": ["Dana has worked for you for two years and used to be the one you never worried about. Since the summer three launches have gone out late. For two of them, sales heard about it from a customer.",
               "You asked for half an hour in a room with a door. You wrote: \u201cI'd like to talk about the last three launches.\u201d Nobody else knows."],
     "goal": "Find out what is in the way, agree what changes, and leave Dana knowing where she stands.",
     "start": "open",
     "nodes": {
         "open": {"say": [(None, "Dana", "You wrote that it's about the launches. Go on, then.", "She has brought a notebook and hasn't opened it.")],
                  "go": [(None, "react")],
                  "opts": [
                      _o("facts", "The last three went out late, and twice sales heard it from a customer. I want to understand what is happening, and agree with you what changes.", {"open": 1, "clear": 1},
                         "Facts she can check, and what the talk is for. She doesn't have to guess how bad it is."),
                      _o("sandwich", "First of all, you do so many things well, and everybody likes working with you. There are just one or two small things about the launches that we could perhaps look at together.", {"clear": -1},
                         "She knows it isn't small. Praise wrapped round the problem makes her doubt the praise and miss the problem."),
                      _o("label", "I'd rather be honest with you: people are losing confidence in you, because you don't finish things.", {"open": -1, "fair": -1},
                         "\u201cPeople\u201d can't be answered, and \u201cyou don't finish things\u201d is about who she is, not what happened."),
                  ]},
         "react": {"say": [(("open", 3), "Dana", "I know. I've been putting out fires since May. I stopped telling anyone because I kept thinking I'd catch up.", "She opens the notebook."),
                           (("low", "open", 1), "Dana", "Which people?", "She puts the pen down."),
                           (None, "Dana", "Some of that wasn't me. Engineering moved the date twice.", None)],
                   "go": [(("open", 3), "truth"), (None, "guarded")],
                   "opts": [
                       _o("ask", "What got in the way? Take the pricing launch, and tell me from the beginning.", {"open": 1},
                          "One case, told in order, brings out causes. \u201cWhy are you always late?\u201d brings out excuses."),
                       _o("argue", "Everyone has dependencies. The dates speak for themselves.", {"open": -1},
                          "The dates say that it was late. They don't say why, and she has just learned not to tell you."),
                       _o("take", "Then leave the launches with me until things settle.", {"fair": -1, "open": -1},
                          "You solved it before you knew what it was, and took away part of her job in one sentence."),
                   ]},
         "truth": {"say": [(None, "Dana", "In May I got Marek's product on top of mine. Nobody ever said which one comes first, so every week it's whoever shouts. And I'm not sleeping. There are things going on at home.", "She says the last part to the table.")],
                   "go": [(None, "want")],
                   "opts": [
                       _o("offer", "Thank you for telling me. You don't owe me any details. HR can tell you what support there is, and I'll back it. The two products with no order: that one is mine to fix.", {"open": 1, "fair": 1},
                          "You left her private life private, told her where support is, and took the part of the problem that is yours.", "support"),
                       _o("dig", "I'm sorry, I had no idea. What is going on at home? Tell me everything, so that I know what we're dealing with and can explain it if somebody asks why the launches slipped.", {"open": -1, "fair": -1},
                          "It is kindly meant, and it is not yours to ask. In many places questions about health or family can also become a legal problem. Offer support and let her choose what to say."),
                       _o("push", "We all have things at home, and I'm sorry about yours. But let's stay with the launches, because that is what we are here for.", {"open": -2, "fair": -1},
                          "She told you something hard to say. She won't do it again, and you may have been told about a need the company has to respond to."),
                   ]},
         "guarded": {"say": [(None, "Dana", "It's been a lot. I'll try harder.", "She looks at the clock over the door.")],
                     "go": [(None, "want")],
                     "opts": [
                         _o("stop", "\u201cTry harder\u201d worries me, because I think you already are. If you could take one thing off your list, which one?", {"open": 2},
                            "You didn't accept the promise that ends the talk. The question gives her a safe way to say what is wrong.", "asked"),
                         _o("fine", "Good, that is what I hoped to hear. You know what you're doing. Let's see how next month goes, and we'll talk again if we have to.", {"clear": -1},
                            "Both of you are relieved, and nothing has changed. The next talk will be harder."),
                         _o("threat", "I hope so. If this goes on, we'll have to think about whether you have a future here.", {"fair": -1, "open": -1},
                            "A threat, before anyone has said what is expected or offered any help. Something like this should only be said once HR is involved, and as a fact, not as pressure."),
                     ]},
         "want": {"say": [(("mark", "support"), "Dana", "All right. And the launches. What do you want from me, exactly?", None),
                          (("mark", "asked"), "Dana", "Marek's product. I've had both since May and nobody said which comes first. So, what do you want from me?", "It is the longest thing she has said."),
                          (None, "Dana", "So what do you want from me?", None)],
                  "go": [(None, "need")],
                  "opts": [
                      _o("page", "One page for each launch: a date you believe in, and sales has it two weeks ahead. The mobile launch first, by the thirtieth. If the date moves, sales hears it from you the same day.", {"clear": 2},
                         "She can check this herself. A date that moves is allowed. A date that moves in silence is not."),
                      _o("own", "I need you to take more ownership. Think like the owner of the whole product, get ahead of the problems, and bring sales and engineering along with you from the first day, not the last.", {"clear": -1},
                         "She will nod. Ask ten people what it means on Monday morning and you get ten answers."),
                      _o("never", "I want every launch on time from now on. No surprises, not for me and not for sales.", {"clear": 1, "fair": -1},
                         "Clear, but half of it isn't in her hands. She will learn to give you late dates, not good ones."),
                  ]},
         "need": {"say": [(("open", 4), "Dana", "Then I need the second product off my list until March. And when I ask you which comes first, I need an answer, not \u201cboth\u201d.", "She doesn't look away this time."),
                          (("open", 2), "Dana", "It would help to have less on.", None),
                          (None, "Dana", "Fine.", "She writes something down and turns the notebook over.")],
                  "go": [(None, "formal")],
                  "opts": [
                      _o("give", "The second product goes to Omar until the first of March. I'll tell Omar today. And if you ask me which comes first, you'll have an answer the same day.", {"open": 1, "fair": 1},
                         "You asked for something and gave something, with a name and a date. Now it is an agreement.", "relief"),
                      _o("see", "I hear you, and I know it's a lot. Let me see what I can do about the second product. I'll have to talk to a few people first, and I can't promise anything for this quarter.", {"clear": -1},
                         "She has heard this before. She will plan as if the answer were no."),
                      _o("tight", "That won't work, I'm afraid. Everyone's stretched, and I'd only be giving it to somebody who is just as full as you are.", {"open": -1, "fair": -1},
                         "If nothing can move, you have asked for a different result from the same week. If that is the truth, say what she may do less well."),
                  ]},
         "formal": {"say": [(("low", "open", 1), "Dana", "Is this going in my file?", None),
                            (None, "Dana", "Can I ask you something? Is this official? Am I going to lose my job?", None)],
                    "go": [(None, "close")],
                    "opts": [
                        _o("straight", "This is an informal talk. If it doesn't get better, a formal plan with HR could be next. You'd hear that from me first, and you'd have help and time. I expect this to work.", {"clear": 1, "fair": 1, "open": 1},
                           "She asked the real question and got a real answer. Check with HR beforehand what you can say here: the steps differ from company to company and from country to country."),
                        _o("soothe", "No, no, please don't worry about that. Nobody is talking about your job. This is only a chat between the two of us.", {"clear": -1, "fair": -1},
                           "It feels kind for a minute. If it does become formal, she'll remember that you said this."),
                        _o("wall", "I can't comment on that. If you want to know what the process is, you'd have to ask HR.", {"open": -1, "clear": -1},
                           "She'll take it as a yes. If there is something you are not allowed to say, say that there is, and who can."),
                    ]},
         "close": {"say": [(("open", 4), "Dana", "Okay. That's a lot better than what I was expecting.", None),
                           (None, "Dana", "Okay.", "She closes the notebook.")],
                   "go": [],
                   "opts": [
                       _o("weekly", "Twenty minutes, every Tuesday, until the end of February. I'll write down what we agreed this afternoon, and you correct what I got wrong.", {"clear": 1, "fair": 1},
                          "A rhythm and a note she can correct. You will see a problem in days, not after the next launch."),
                       _o("door", "This was a good talk, and I'm glad we had it. You know that my door is always open, so come by whenever something is bothering you, big or small.", {"clear": -1},
                          "She didn't come through that door since May. Why would she now?"),
                       _o("watch", "Good. I'll be keeping a close eye on the next one, so let's make sure that it goes well.", {"open": -1},
                          "She hears that you expect her to fail. Say when you will talk again instead."),
                   ]},
     },
     "endings": [
         (("low", "fair", 0), "She calls HR", "That evening Dana writes to HR and describes the talk, line by line. You will be asked about it, and you won't like how it reads."),
         ((("clear", 5), ("open", 4)), "She corrects your notes", "Your note goes out at four. At five it comes back with one date changed and a line added at the bottom: \u201cThanks for not doing this by email.\u201d The mobile launch moves by three days in January. Sales hears it from her the same morning."),
         (("clear", 5), "She does exactly what is written", "The pages arrive on time and are correct. She doesn't tell you anything else. In February you learn from someone in support that she is still working on both products."),
         (("open", 4), "She likes you, and doesn't know what you want", "She tells a friend that it went well. When the friend asks what you agreed, she has to think. You will have the same talk in March."),
         (None, "She updates her CV", "She goes back to her desk and answers emails until six. On Thursday she takes a call in the stairwell. She was right not to say anything, she thinks: nothing would have changed."),
     ],
     "write": {"ask": "Write the note you send Dana this afternoon.", "who": "To Dana, from you",
               "rules": [{"kind": "length", "low": 40, "high": 180, "yes": "{hit} words: short enough to be read twice.", "no": "{hit} words. Between 40 and 180 is enough for what was agreed."},
                         {"kind": "date", "yes": "There is a day in it.", "no": "No day or date. When does she show you the first page?"},
                         {"kind": "any", "words": ("i'll", "i will", "i have asked", "i've asked", "my part", "from me"), "yes": "It says what you will do as well.", "no": "It only says what she must do. What was your part?"},
                         {"kind": "any", "words": ("correct", "wrong", "missed", "change anything", "add", "tell me if", "agree"), "yes": "She is asked to correct it.", "no": "Ask her to correct it. Then it is a record you both stand behind."},
                         {"kind": "avoid", "words": ("sleep", "sleeping", "home", "health", "ill", "illness", "family", "personal"), "yes": "Nothing private is written down.", "no": "Take this out: {hit}. What she told you about her private life doesn't belong in a note about launches."},
                         {"kind": "avoid", "words": ("attitude", "ownership", "always", "never", "disappointed", "lazy", "careless"), "yes": "It describes work, not character.", "no": "Words that judge or exaggerate: {hit}. Say what happened instead."}],
               "model": "Dana, thank you for today. This is what I took away. From now on every launch has one page with a date you believe in, and sales gets it two weeks ahead. The first is the mobile launch, by 30 January. If a date moves, you tell sales the same day. My part: Omar takes the second product until 1 March, and when you ask which comes first, I answer that day. We meet for twenty minutes every Tuesday until the end of February. Please correct anything I got wrong."}},

    # ================================================================================================ 2. two rival leads
    {"id": "rivals", "title": "Two leads, one checkout", "with": "Ines and Tom, product leads",
     "line": "Calm two people who both think the same area is theirs, and make the decision you put off.", "minutes": 8,
     "brief": ["Ines and Tom each lead a team for you. Both are good. This morning there are two messages waiting. Ines: \u201cTom presented my checkout plan to the board as if it were his.\u201d Tom: \u201cInes is blocking my team again. I can't hit my number like this.\u201d",
               "Their teams have started to take sides in the lunch queue."],
     "goal": "Hear both, decide who owns checkout, and leave them able to work together next week.",
     "start": "first",
     "nodes": {
         "first": {"say": [(None, "", "Two messages, and it is ten past nine. What do you do first?", None)],
                   "go": [(None, "ines")],
                   "opts": [
                       _o("each", "Talk to each of them alone today, with the same questions. Then to both together tomorrow.", {"open": 1, "fair": 1},
                          "Each can speak without performing for the other, and both get the same treatment."),
                       _o("room", "Put both in a room now and get it over with, before the rest of the company starts talking about it.", {"open": -1},
                          "With the other one listening, each defends a position. You'll hear the argument again, not the reason for it."),
                       _o("forward", "Send Tom's message on to Ines, so that everything is in the open and nobody can say you hid it.", {"open": -1, "fair": -1},
                          "He wrote that to you. Now both have learned not to write you anything true."),
                   ]},
         "ines": {"say": [(("low", "open", 1), "Ines", "I've said what I had to say in my message.", "She stays standing."),
                          (None, "Ines", "That plan took me two months. He stood up there and said \u201cwe\u201d, and he didn't mean me. I want you to tell him it was mine.", None)],
                  "go": [(None, "tom")],
                  "opts": [
                      _o("both", "Tell me what happened, the way you saw it. And then: what would have to be true in a month for you to say it's solved?", {"open": 1},
                         "She gets to tell it. The second question moves her from Thursday's meeting to next month."),
                      _o("meant", "I'm sure he didn't mean it like that. You know Tom, he gets carried away on a stage.", {"open": -1, "fair": -1},
                         "You haven't spoken to him yet, and you are already explaining him to her."),
                      _o("side", "You're right, and I'm sorry. It was your work. I'll deal with Tom today.", {"fair": -1},
                         "She is pleased for a day. You have decided before hearing the second half, and Tom will know by lunch.", "side"),
                  ]},
         "tom": {"say": [(("mark", "side"), "Tom", "I hear you've already made up your mind.", "He doesn't sit down."),
                         (("low", "open", 1), "Tom", "I'd rather get back to work, if that's all right.", None),
                         (None, "Tom", "You asked me to give that talk, the night before. I should have said whose work it was. I didn't, and I noticed it while I was standing there.", "He rubs his eyes.")],
                 "go": [(None, "cause")],
                 "opts": [
                     _o("need", "Thank you for saying that. What do you need from her area to reach your number?", {"open": 1},
                        "You let him say it himself, and went on to what lies under it."),
                     _o("sorry", "You embarrassed her. Go and apologise, then we talk.", {"open": -1},
                        "He may well owe her that. Ordered, it is worth nothing to either of them. Ask him what he wants to do about it."),
                     _o("point", "You both have a point, and I can see how it happened.", {"clear": -1},
                        "True, and no help. He came for a decision, and leaves with a compliment."),
                 ]},
         "cause": {"say": [(None, "", "In the evening you open their goals for the year. Ines: checkout conversion, up two points. Tom: checkout conversion, up two points. You wrote both.", None)],
                   "go": [(None, "decide")],
                   "opts": [
                       _o("mine", "Tell both tomorrow, first thing: \u201cI gave you the same goal. That was my mistake, and I'm going to fix it now.\u201d Then decide.", {"clear": 1, "fair": 1, "open": 1},
                          "Two good people behaved badly inside something you built. Saying so takes half the heat out of the room.", "mine"),
                       _o("split", "Ask them to agree a split between themselves by Friday. They know the work best, and people keep to what they have agreed themselves.", {"clear": -1},
                          "They can't bargain over something only you can give. The one who is more tired gives in."),
                       _o("joint", "Make them joint owners of checkout, with one shared goal, so that neither of them loses.", {"clear": -2},
                          "It is the present situation, with a name."),
                   ]},
         "decide": {"say": [(("mark", "mine"), "Ines", "All right. Thank you for saying that. So who owns it?", "Tom looks up as well."),
                            (None, "Ines", "So who owns it?", "Nobody has touched the coffee.")],
                    "go": [(None, "lost")],
                    "opts": [
                        _o("ines", "Ines owns checkout. Tom owns everything before it, up to the full basket. It is her plan, and she has the team for it. Each of you has one number now, and they are different.", {"clear": 2},
                           "A name, a border, a reason. It can be wrong and still be better than none.", "decided"),
                        _o("trial", "Tom for now, since he's further along and we can't lose the quarter. Ines, you stay close to it and advise him. We'll see how it looks in the summer, and then we decide it properly.", {"fair": -1},
                           "For now, until when? Ines will spend six months preparing for the summer."),
                        _o("word", "I don't like the word “own”. We're one team, and the customer doesn't care which of us has it.", {"clear": -1},
                           "It sounds generous. On Monday two people will again decide the same thing in two different ways."),
                    ]},
         "lost": {"say": [((("mark", "decided"), ("open", 4)), "Tom", "So I lost.", "He says it to you, not to the table."),
                          (("mark", "decided"), "Tom", "Noted.", "He is typing."),
                          (None, "Tom", "Then I'll carry on as before, I suppose.", None)],
                  "go": [(None, "next")],
                  "opts": [
                      _o("say", "You lost checkout, and I know you wanted it. But four in five visitors never reach her page, so I think yours is the bigger half. If you see it differently, tell me by Monday.", {"open": 1, "fair": 1},
                         "You called it a loss, because it is one, and gave him a real reason and a way to come back."),
                      _o("nowin", "It isn't about winning or losing. We all want the same thing, and in a year nobody will remember who had which page.", {"open": -1},
                         "For him it is, and now he knows that he can't say so to you."),
                      _o("soon", "I know. There'll be something bigger for you soon, I'm quite sure of that. I can't say more about it today, but I have you in mind.", {"clear": -1, "fair": -1},
                         "He will wait for it, and remember it. Don't promise what you haven't got."),
                  ]},
         "next": {"say": [(None, "", "Ines has already picked up her laptop. There is a minute left. What do you ask of them for the next time they disagree?", None)],
                  "go": [],
                  "opts": [
                      _o("rule", "You get one day to settle it between you. If you can't, you come to me together, with one page that has both views on it.", {"clear": 1, "open": 1},
                         "It gives them the first try and makes them write down each other's view. You stay out of the small ones and hear the big ones early."),
                      _o("adults", "I expect you both to behave like adults. You're senior people, you like each other, and I don't want to sit in the middle of this again.", {"open": -1},
                         "They'll be polite in front of you."),
                      _o("copy", "Copy me on everything between you from now on, so that I see it coming next time.", {"open": -1, "clear": -1},
                         "You have made yourself the postman. Every message is now written for you."),
                  ]},
     },
     "endings": [
         (("low", "fair", 0), "They agree about one thing", "They have lunch together on Friday, for the first time since spring. The subject is you."),
         ((("mark", "decided"), ("clear", 4), ("open", 4)), "It is quiet, and it isn't cold", "On Wednesday Tom asks Ines for ten minutes and says it about the board talk himself. In the monthly review he starts his part with \u201cthis is what checkout needs from us\u201d. In March they disagree again. You get one page."),
         ((("mark", "decided"), ("clear", 3)), "The border holds, the mood doesn't", "Everyone knows who owns checkout. Neither of them tells you how they feel about it. You hear from an engineer that the two teams have stopped eating together."),
         (("open", 4), "You were a good listener", "Both tell other people that you understood them. On Monday both teams change the same page."),
         (None, "Nothing was decided", "Two weeks later there are two new messages waiting, and they are longer. One of them mentions leaving."),
     ],
     "write": {"ask": "Write the decision, for Ines, Tom and both teams.", "who": "To both teams, from you",
               "rules": [{"kind": "length", "low": 40, "high": 180, "yes": "{hit} words: short enough to be read twice.", "no": "{hit} words. Between 40 and 180 is enough for one decision."},
                         {"kind": "names", "words": ("Ines", "Tom"), "yes": "Both names are there.", "no": "Missing: {hit}. Both teams look for their own lead's name first."},
                         {"kind": "any", "words": ("owns", "own", "decides", "responsible"), "yes": "It says who decides.", "no": "It doesn't say who owns what. That is the message."},
                         {"kind": "any", "words": ("because", "reason", "since", "why"), "yes": "It gives a reason.", "no": "No reason given. People will make one up, and it won't be a kind one."},
                         {"kind": "any", "words": ("my mistake", "i gave", "i set", "my fault", "i should", "i wrote"), "yes": "You take your part.", "no": "Your part is missing: both had the same goal, and you set it."},
                         {"kind": "avoid", "words": ("both sides", "drama", "conflict", "fight", "argument", "behave", "adults"), "yes": "It doesn't tell the teams about the quarrel.", "no": "Leave the quarrel out: {hit}. The teams need the decision, not the story."}],
               "model": "From today Ines owns checkout, from the full basket to the receipt. Tom owns everything before it, from the first visit to the full basket. Until now I had given both the same goal, and that was my mistake. I decided it this way because the checkout plan is Ines's and her team is set up for it, and because four in five visitors leave before they get that far, which is the work I want Tom on. If something falls between the two, they settle it within a day or bring it to me together. Questions to me, today or tomorrow."}},

    # ================================================================================================ 3. the product is ending
    {"id": "ending", "title": "Lantern is ending", "with": "Your team of nine",
     "line": "Tell a team that its product is ending, and answer what they ask.", "minutes": 9,
     "brief": ["Lantern stores family photos and prints them as books. Nine people have built it for three years. The decision to end it was made on Tuesday. You were in the room, and in the end you agreed.",
               "Sales stop on 31 March and the product is switched off on 30 June. Six of the nine have a place on other teams. Three posts will close. HR has checked the steps the law asks for here, and has a time today for each of the three. It is eight in the morning."],
     "goal": "The team hears it from you, all of it that you are allowed to say, in an order that is fair.",
     "start": "order",
     "nodes": {
         "order": {"say": [(None, "", "Nobody knows yet. Who hears it first?", None)],
                   "go": [(None, "first")],
                   "opts": [
                       _o("three", "The three whose posts close, one at a time, this morning, from me, with HR there. Then the whole team at eleven.", {"fair": 2},
                          "Nobody should learn in front of eight colleagues that it is them. Whether you may tell them first, and how, is a question for HR where you work: in some countries staff representatives come first.", "told"),
                       _o("all", "Everybody at once, at eleven. It's more equal, and nobody hears it second-hand.", {"fair": -1},
                          "It is equal for the six. The other three find out while everyone looks round the room."),
                       _o("mail", "An email tonight, so that people can take it in quietly at home and come in tomorrow with their questions.", {"fair": -1, "open": -1},
                          "They would be alone with it, with nobody to ask, and it would be in every chat by eight."),
                   ]},
         "first": {"say": [(None, "", "Eleven o'clock. Someone has brought cake, for a birthday. They look at you. What is your first sentence?", None)],
                   "go": [(None, "us")],
                   "opts": [
                       _o("plain", "Lantern is ending. We stop selling it on 31 March and switch it off on 30 June. That is decided. I'll tell you why and what it means for you, and I'll stay for every question.", {"clear": 2, "open": 1},
                          "The news in three words. While they wait for it, they can't hear anything else.", "plain"),
                       _o("journey", "Thank you all for coming. As you all know, the market has been difficult, and we've been on quite a journey together. I want to start by saying how proud I am of what this team has built.", {"clear": -1, "open": -1},
                          "They knew at \u201cas you all know\u201d. Every further sentence is about you finding it hard."),
                       _o("news", "I have some exciting news about where the company is going next, and what it means for Lantern.", {"fair": -1, "open": -1},
                          "It isn't, and they'll remember the word for years."),
                   ]},
         "us": {"say": [(None, "Sofia", "Was it us? Did we do something wrong?", "She has been here from the first week.")],
                "go": [(("mark", "told"), "jobs"), (None, "jobsopen")],
                "opts": [
                    _o("numbers", "No. It needs about twenty thousand paying customers to carry itself. It has four thousand, and good work brought it there from three. I kept it going longer than I should have.", {"open": 1, "fair": 1},
                       "An answer, the numbers behind it, and your own part. They can disagree with it, because they can see it."),
                    _o("amazing", "Of course not! You're all amazing, and I've told everyone so. Nobody upstairs has a single bad word to say about this team. Sometimes these things just happen, and to the very best people too.", {"clear": -1},
                       "Then why is it ending? She asked for a reason and got a compliment."),
                    _o("issues", "There were some issues with delivery along the way, and we can all learn from that. But I'd rather look forward today.", {"open": -1, "fair": -1},
                       "You have blamed them, and closed the subject in the same breath."),
                ]},
         "jobs": {"say": [(None, "Jonas", "Are people losing their jobs?", "Two people look at the floor. You know why.")],
                  "go": [(None, "customers")],
                  "opts": [
                      _o("yes", "Yes. Three posts close. Those three have heard it from me already. I won't say who; that is up to them. The other six have a place, and each of you hears yours today.", {"clear": 1, "fair": 1},
                         "A straight answer, the number, no names, and nobody goes home tonight wondering."),
                      _o("wall", "That is a fair question, and I understand why you ask it. I can't say anything about that at the moment, but as soon as I'm allowed to, you will be the first to know. Please bear with me.", {"clear": -1, "open": -1},
                         "Three people in the room know the answer. The rest will now ask each other."),
                      _o("nobody", "Nobody needs to worry today. We look after our people here, and we always have.", {"fair": -2, "clear": -1},
                         "It isn't true, and three people in the room know it isn't."),
                  ]},
         "jobsopen": {"say": [(None, "Jonas", "Are people losing their jobs?", "Everyone stops moving.")],
                      "go": [(None, "customers")],
                      "opts": [
                          _o("hour", "Yes. Three posts close. I should have spoken to those three before this meeting, and I didn't. They hear it from me within the hour, alone. The other six hear today where they go.", {"clear": 1, "fair": 1},
                             "It is a hard hour that could have been avoided. Saying that, and making it short, is the best that is left."),
                          _o("wall", "That is a fair question, and I understand why you ask it. I can't say anything about that at the moment, but as soon as I'm allowed to, you will be the first to know. Please bear with me.", {"clear": -1, "open": -1},
                             "It is a yes, for all nine of them, until someone says otherwise."),
                          _o("nobody", "Nobody needs to worry today. We look after our people here, and we always have.", {"fair": -2, "clear": -1},
                             "Three of them will be told otherwise this afternoon. None of the nine will believe your next sentence."),
                      ]},
         "customers": {"say": [(("low", "open", 1), "Mia", "And the customers?", "She doesn't look at you."),
                               (None, "Mia", "People have ten years of their children in there. What do we tell them?", None)],
                       "go": [(None, "october")],
                       "opts": [
                           _o("help", "That they can download everything, in one go, until 30 June, and that a person helps when it fails. I'd like you to build that part with us. What am I forgetting?", {"open": 1, "clear": 1},
                              "It treats the customers well, and it gives the team something decent to do with the last three months."),
                           _o("market", "Marketing will handle that. They have a plan for the announcement, the emails and the help pages, so you won't have to deal with angry customers on top of everything else.", {"open": -1},
                              "They made it, and they know what will break. You have told them that the last part is no longer theirs."),
                           _o("quiet", "We'll keep it quiet for as long as we can, so that they don't all leave at once.", {"fair": -1, "open": -1},
                              "You are asking nine people to lie on the support line."),
                       ]},
         "october": {"say": [(("low", "open", 1), "Jonas", "Right.", "He was going to say something else."),
                             (None, "Jonas", "In October you said Lantern was safe. I bought a flat in November.", "It is very quiet.")],
                     "go": [(None, "end")],
                     "opts": [
                         _o("did", "I did say that. I believed it, and I had no business saying it so firmly. In November I knew it was in doubt, and I didn't tell you. I'm sorry.", {"open": 1, "fair": 1},
                            "He isn't asking you to change it. He wants to know whether you remember. Ask HR and your boss beforehand what you may say about the past, and don't make up the rest."),
                         _o("fast", "I understand that this is hard. Things move quickly in this business, and none of us could have known it then.", {"open": -1},
                            "It sounds as if it had happened to you as well. You were in the room on Tuesday."),
                         _o("never", "I never said it was guaranteed. I said that we had no plans at the time, and that was true.", {"open": -1, "fair": -1},
                            "Perhaps not, in those words. You won the point, and lost the room."),
                     ]},
         "end": {"say": [(None, "", "The questions have stopped. The cake is still in its box. How do you close?", None)],
                 "go": [],
                 "opts": [
                     _o("stay", "Nobody has to ship anything today. I'm here until six, for anyone. Tomorrow at ten you get all of this in writing, with the dates, and on Friday my answers to what I couldn't answer now.", {"clear": 1, "open": 1},
                        "Time, a place, paper, and a day when you come back. People hear very little after the first sentence."),
                     _o("sprint", "All right. I know this is a lot to take in. Let's finish the sprint strongly and show everyone what this team is made of.", {"fair": -1, "open": -1},
                        "For whom?"),
                     _o("drinks", "Drinks tonight, everyone, on me! After a day like this we should be together, and nobody should sit at home alone.", {"open": -1},
                        "Some will want that, next week, and with each other. Tonight three people would have to smile."),
                 ]},
     },
     "endings": [
         (("low", "fair", 1), "The room tells the story for you", "By the evening an account of the meeting is going round the company. It quotes you exactly. For the next year, whenever you say that something is safe, somebody will smile."),
         ((("mark", "plain"), ("clear", 4), ("open", 4)), "They stay to finish it", "Sofia comes back at four, with a list of what could go wrong with the download. All nine are there on the last day. In September one of the three writes to ask if you'd be a reference. You are."),
         (("clear", 4), "They know what happens, and don't talk to you about it", "The dates are kept. Nobody comes to the room in the afternoon. The questions people still have, they ask each other, and some of the answers are wrong."),
         (("open", 4), "They trust you, and don't know the dates", "Several people thank you for being honest. On Monday four of them ask, separately, when exactly it ends and what they are supposed to do until then."),
         (None, "They hear the rest from someone else", "People leave the room in twos and threes. By lunch there are three versions. In one of them the whole department closes."),
     ],
     "write": {"ask": "Write the message the team reads tomorrow at ten.", "who": "To the Lantern team, from you",
               "rules": [{"kind": "length", "low": 60, "high": 260, "yes": "{hit} words: enough, and not a letter.", "no": "{hit} words. Between 60 and 260: the facts, the dates, the next step."},
                         {"kind": "any", "words": ("ending", "ends", "end", "stop", "stops", "close", "closes", "switched off", "switch off"), "yes": "It says that it ends.", "no": "It never says that Lantern is ending. Someone who missed the meeting has to be able to tell."},
                         {"kind": "date", "yes": "The dates are in it.", "no": "No dates. That is what people will look for in it."},
                         {"kind": "any", "words": ("because", "why", "reason", "needs", "needed"), "yes": "It gives the reason again.", "no": "Give the reason again. Most of them didn't hear it the first time."},
                         {"kind": "any", "words": ("question", "questions", "ask", "talk to me", "call me"), "yes": "It says where to go with questions.", "no": "Where do they go with questions, and until when?"},
                         {"kind": "avoid", "words": ("exciting", "excited", "journey", "sunset", "sunsetting", "opportunity", "opportunities", "family", "rightsizing", "streamline", "bittersweet"), "yes": "It uses plain words.", "no": "Words people see through: {hit}."}],
               "model": "Lantern is ending. We stop selling it on 31 March and switch it off on 30 June. It needs about twenty thousand paying customers to carry itself and has four thousand, and I don't see a way to close that gap. It isn't because of your work. Three posts close, and those three people have been told. Everybody else heard yesterday which team they join, on 1 July. Until then we have one job: every customer can download every photo, and a person helps when it fails. Mia leads that. I'm in the Lantern room every day this week from two to four for questions, and on Friday at ten I'll answer the ones I couldn't answer yesterday."}},
]
TALK: dict = {t["id"]: t for t in TALKS}


def holds(cond, st):
    """Is a condition met? None = always; a tuple of conditions = all of them."""
    if cond is None:
        return True
    if isinstance(cond[0], (tuple, list)):
        return all(holds(c, st) for c in cond)
    if cond[0] == "mark":
        return cond[1] in st["marks"]
    if cond[0] == "low":
        return st[cond[1]] <= cond[2]
    return st[cond[0]] >= cond[1]


def begin():
    return {"open": START, "clear": START, "fair": START, "marks": []}


def said(node, st):
    """What the other person says at this point: {who, text, stage}."""
    for cond, who, text, stage in node["say"]:
        if holds(cond, st):
            return {"who": who, "text": text, "stage": stage or ""}
    return {"who": "", "text": "", "stage": ""}


def shown(talk_id, at, opts):
    """The lines in the order they are shown: always the same for one place in one talk, but never "the good one first"."""
    seed = 7
    for ch in talk_id + at:
        seed = (seed * 31 + ord(ch)) % 1000003
    left, out = list(opts), []
    while left:
        out.append(left.pop(seed % len(left)))
        seed = (seed * 31 + 17) % 1000003
    return out


def play(talk_id, path):
    """Play the talk again from the ids of the lines that were chosen. -> {"ok", "turns", "now", "done", "state", "ending"}.
    turns: [{who, text, stage, you, why, moves}]; now = {who, text, stage, options [{id, text}]} or None when it is over.
    ok is False when the path has a line that isn't on offer at that point."""
    talk = TALK.get(talk_id)
    if talk is None:
        return {"ok": False}
    st = begin()
    at = talk["start"]
    turns = []
    path = list(path or [])
    while at:
        node = talk["nodes"][at]
        line = said(node, st)
        if len(turns) >= len(path):
            return {"ok": True, "turns": turns, "now": dict(line, options=[{"id": o["id"], "text": o["text"]} for o in shown(talk_id, at, node["opts"])]), "done": False, "state": st, "ending": None}
        hit = [o for o in node["opts"] if o["id"] == path[len(turns)]]
        if not hit:
            return {"ok": False}
        o = hit[0]
        moves, full = [], False   # full: it would have helped, but there was nothing left to gain
        for k in KEYS:
            before = st[k]
            st[k] = max(0, min(TOP, before + o["fx"].get(k, 0)))
            full = full or (o["fx"].get(k, 0) > 0 and st[k] == before)
            if st[k] != before:
                moves.append([k, st[k] - before])
        if o["mark"]:
            st["marks"] = st["marks"] + [o["mark"]]
        turns.append(dict(line, you=o["text"], why=o["why"], moves=moves, full=full))
        at = next((to for cond, to in node["go"] if holds(cond, st)), None)
    if len(path) != len(turns):
        return {"ok": False}
    for cond, head, text in talk["endings"]:
        if holds(cond, st):
            return {"ok": True, "turns": turns, "now": None, "done": True, "state": st, "ending": {"head": head, "text": text}}
    return {"ok": False}


def card(talk):
    return {k: talk[k] for k in ("id", "title", "with", "line", "minutes")}


def length(talk):
    """How many turns the talk has (the branches are equally long)."""
    n, at = 0, talk["start"]
    while at:
        n += 1
        go = talk["nodes"][at]["go"]
        at = go[0][1] if go else None
    return n
