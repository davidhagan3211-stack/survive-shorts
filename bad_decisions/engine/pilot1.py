"""Pilot 1 "Act Natural" (proposal, 2027-01-02): dialogue, pauses, sounds. No times are typed in: sound.py measures the real takes.
("who", "words", pause before the line in seconds, "delivery") or ("sfx", name, pause before, seconds it owns, "picture")"""
SCRIPT = [
 ("sfx", "door", .0, .5, "Finn bursts in"),
 ("finn", "Gaz! Did the landlady call?", .1, "panicked, out of breath"), ("gaz", "Yeah. I told her you died.", 1.1, "helpful"), ("finn", "You told her I died?!", .35, "horrified"), ("gaz", "She took it really well.", .55, "reassuring"),
 ("sfx", "knock", .55, .75, "both look at the door"), ("finn", "That's her!", .1, "strangled whisper"), ("gaz", "Act natural.", .8, "calm expert"),
 ("sfx", "thud", .9, .5, "Finn plays dead, falls like a plank onto the sofa"), ("sfx", "crunch", .2, .9, "Gaz eats toast"), ("sfx", "door", .1, .6, "Ruth walks in, Mo behind her with a wreath bigger than he is"),
 ("ruth", "So it's true.", .5, "flat"), ("gaz", "Yeah. He went doing what he loved.", .7, "solemn"), ("ruth", "Which was?", .25, "dry"), ("gaz", "Avoiding you.", .7, "no malice"),
 ("mo", "He's still warm!", .6, "sobbing on Finn's chest"), ("gaz", "He's by the radiator.", .6, "practical"), ("mo", "I'll do the funeral. I know a man with a horse!", .3, "brave, through tears"),
 ("ruth", "Shame. I brought his deposit back. Two thousand pounds.", .5, "takes out a fat envelope"), ("sfx", "ping", .25, .7, "one of Finn's eyes opens"), ("ruth", "It goes to his next of kin.", .1, "casual"), ("gaz", "Hello.", .5, "hand out, no hesitation"),
 ("sfx", "kick", .25, .35, "Finn's foot kicks Gaz"), ("mo", "He kicked!", .1, "hope"), ("gaz", "That's just gas.", .6, "medical"),
 ("sfx", "door", .3, .5, "Nia walks in with shopping, stops"), ("nia", "Why's Finn dead?", .3, "unimpressed"), ("gaz", "Two grand.", .6, "that explains everything"), ("nia", "I was his wife.", .9, "hand on heart, instant grief"), ("mo", "So was I!", .35, "completely sincere"),
 ("finn", "I haven't got a wife! I'm not even fucking dead!", .45, "sits bolt upright"), ("sfx", "silence", .0, .9, "nobody moves"), ("ruth", "I know. Dead men don't sweat.", .0, "has known since the door"),
 ("finn", "Do I still get the two grand?", .7, "hopeful"), ("ruth", "There's no two grand. You owe me three months' rent.", .5, "envelope turns round: FINAL DEMAND"),
 ("sfx", "sofa", .7, .7, "Finn very slowly lies down again and shuts his eyes"), ("finn", "Tell her I died.", .2, "without moving his lips"), ("gaz", "Doesn't matter. Arrears come out of the estate.", .6, "suddenly a solicitor; everyone stares at him"),
 ("sfx", "neigh", .8, 1.2, "everybody turns: a real horse in the doorway, black funeral feathers on its head"), ("mo", "Who's going to tell the horse?", .5, "whispers"), ("sfx", "crunch", .6, .9, "the horse eats Gaz's toast out of his hand"), ("gaz", "He was so young.", 1.0, "looking at his empty fingers"), ("sfx", "silence", 0, .9, "cut")]
PACE = .66                                     # every pause is scaled by this
SCRATCH = dict(finn=("bm_fable", 1.12), gaz=("bm_lewis", .84), ruth=("bf_emma", .95), mo=("bm_daniel", 1.12), nia=("bf_isabella", 1.02))
