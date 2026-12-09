import json
import sys; sys.path.insert(0,"channel2/character"); from hero_id import HERO_TEXT as KIT, REF
KEEP=("Keep the exact place from the first reference image: same architecture, layout, props, palette and lighting. "
"The boy keeps his bold-outline cartoon look while the world around him stays richly painted; he is lit by the scene's own light and casts shadows in it, so he clearly belongs in this world. "
"Hand-painted 2D cartoon storybook style, muted natural palette, painterly textures, cinematic composition, "
"vertical 9:16 frame, no text, no lettering.")
R="channel2/stories/demos/plates/{}.png"; K=REF
J=[
# LIGHTHOUSE: storm survival, a clever trick, a reveal
("lh1","P_lh_ext","Wide shot. {kit} is small in the lower part of the frame, halfway up the wet stone steps at the base of the dark lighthouse, soaked by rain and spray, gripping the rail with one hand and pointing out to sea with the other at the cargo ship's lights heading for the rocks. A wave explodes beside him."),
("lh2","P_lh_lamp","Low angle from the floor. {kit} is pushing up through a trapdoor in the floor of the lamp room, rain dripping from his hair, breathing hard, staring up at the huge dark unlit lens that towers over him."),
("lh3","P_lh_lamp","Close-up. {kit} snaps a red emergency flare alight with both hands; it bursts into blazing red light and sparks, lighting his determined face red from below, the dark lens and brass gears behind him."),
("lh4","P_lh_lamp","Medium shot. {kit} has climbed onto the brass mechanism and is holding the blazing red flare inside the centre of the giant glass lens; the whole lens glows deep red and throws a powerful red beam out through the windows into the storm; he shields his eyes with his other arm."),
("lh5","P_lh_ext","Wide shot from the sea. A huge red beam of light blazes from the top of the lighthouse across the stormy sea and lights up the jagged rocks; the cargo ship is turning hard away from the rocks, churning a white wake."),
("lh6","P_lh_ext","The red beam lights the waves near the ship and reveals an enormous dark scaly sea creature rising out of the water, its huge glowing eye fixed on the lighthouse; the ship is tiny beside it; rain and red light."),
("lh7","P_lh_lamp","Close-up of {kit} in the red-lit lamp room, slowly lowering the flare, eyes wide and frozen with dread, looking out of the window toward the sea."),
# MINE: a mechanism, one chance, consequence for other people
("mn1","P_mine","Low angle, the track running toward the camera. {kit} rides a runaway wooden mine cart racing straight at us down the rails, hair blown back, gripping the rim with both hands, sparks spraying from the wheels, lanterns streaking past."),
("mn2","P_mine","Medium shot from beside the track. {kit} leans far out of the speeding mine cart, stretching a pickaxe toward the rusty iron lever beside the track just ahead; his teeth are clenched, his backpack flapping."),
("mn4","P_mine","Wide shot. {kit}'s mine cart swerves onto the left branch toward the bright daylight exit, tilting on two wheels, while the broken bridge and black chasm of the right branch flash past; dust and sparks."),
("mn5","P_shop","The mine cart with {kit} bursts out of the dark tunnel and smashes through the gift shop porch: souvenir mugs, postcards and plush toy donkeys fly everywhere, {kit} is thrown up out of the cart with flailing arms, tourists dive aside."),
("mn6","P_shop","Aftermath, medium shot. {kit} sits dazed in a heap of plush toy donkeys and postcards inside the wrecked gift shop, a souvenir cowboy hat on his head; a furious shopkeeper stands over him holding out a long receipt; tourists take photos."),
# MARKET: mystery, a choice, a twist
("mk1","P_market","Medium-wide shot. {kit} walks slowly into the frozen market street looking around in disbelief; a pigeon hangs motionless in mid-air right in front of his face; frozen shoppers around him."),
("mk2","P_market","Close-up. {kit}'s finger pokes the frozen arc of poured tea hanging in the air above the cup; it wobbles like jelly; his face behind it amazed."),
("mk3","P_market","Wide shot. In the foreground {kit} is seen from behind, small, looking up the street at a thief frozen mid-leap over a fruit stall clutching a stolen red purse, a furious merchant frozen mid-shout pointing at the thief, a city guard frozen mid-run."),
("mk4","P_market","Medium shot. {kit} carefully pulls the red purse out of the frozen thief's hand with a smug grin, the thief hanging mid-leap in the air above the fruit stall."),
("mk5","P_market","Time restarts: everything moves at once. Pigeons burst into flight around {kit}, apples rain down, tea splashes, the thief lands and sprints off empty-handed; {kit} still holds the red purse up, startled; motion blur."),
("mk6","P_market","Medium close shot. The furious merchant and the city guard grab {kit} by both arms; he holds up the red purse with a weak awkward smile; in the background the real thief waves goodbye from a rooftop."),
]
jobs=[{"id":i,"model":"klein4b","w":576,"h":1024,"seed":8200+n,"refs":[R.format(pl),K],"p":p.format(kit=KIT)+" "+KEEP} for n,(i,pl,p) in enumerate(J)]
json.dump({"_doc":"Style demos stage 2: keyframes edited from the stage-1 plates + Kit's locked reference (FREE CPU).","style":"","chars":{},"jobs":jobs},
          open(sys.argv[1] if len(sys.argv)>1 else "channel2/artgen/demos_keys.json","w"),indent=1)
print(len(jobs))
