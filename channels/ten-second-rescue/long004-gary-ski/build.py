"""Writes script.json for long004 (Gary's ski trip) and checks the lengths of every line. Usage: python build.py"""
import json, os
D = os.path.dirname(os.path.abspath(__file__)); S = []
def P(act, scene, choices, answer, setup, timer, reveal, bridge, pictures, clue, fact, level, t=10):
    S.append(dict(n=len(S) + 1, act=act, scene=scene, choices=choices, answer=answer, timer_seconds=t, setup=setup, timer=timer, reveal=reveal, bridge=bridge, pictures=pictures, clue=clue, fact=fact, difficulty=level))
A, B, C, Z = 'Top of the mountain', 'Speed round', 'The lost hut', 'The way home'
P(A, 'Gary hangs off a snowy cliff by one ragged rope end, minibar under one arm. Four tangled ropes run up to four things at the top', ['Red rope', 'Blue rope', 'Yellow rope', 'Green rope'], 3,
  "Day one of Gary's ski trip, and he's hanging off a cliff! Four ropes. Only one's tied to something solid!",
  "Red! Blue! Yellow! Green! Follow each one all the way up. They cross! Take your time, Gary. Actually, don't!",
  "Red? That's tied to a snowman! Blue? It's tied to a goat! Green? It isn't tied to anything! Yellow! Right around the big tree. Pull!",
  "Wrong rope? Lose a life. You've got five. Gary's on his ninth.",
  ['Snowman slides over the edge and lands on him', 'Goat walks to the edge and looks down at him', 'Loose rope end drops on his helmet', 'Climbs up over the edge beside the tree'],
  'The ropes cross twice, so each must be traced. The colours stay the same from bottom to top', 'Anchor to something solid', 'medium')
P(A, 'Ski rental hut, four pairs of skis on the wall', ['Shiny silver pair', 'Old wooden pair', 'Flame pair', 'Neon pair'], 2,
  "Gary lost his skis on the way down. Four pairs left. Which ones really match?",
  "Silver! Wooden! Flames! Neon! Three of these pairs have something wrong. No, Gary, flames don't make them faster!",
  "Silver? One's shorter! He's going in circles! Flames? One's got no binding! Neon? That one's cracked! Old wood! Same length, both whole.",
  "They smell like cheese. They work.",
  ['Skis in a tight circle, dizzy', 'One ski leaves without him', 'Neon ski folds in half under him', 'Slides off proudly on the wooden pair'],
  'Silver: one ski clearly shorter. Flames: one has no binding. Neon: crack across one ski. Wooden: identical, scratched, both bindings', 'Matching length and working bindings', 'medium')
P(A, 'Trail junction with four wooden signs, symbols only', ['Green circle', 'Blue square', 'Black diamond', 'Two black diamonds'], 1,
  "It's Gary's first time on skis, ever. Which sign does he follow?",
  "Green circle! Blue square! Black diamond! Or two black diamonds! Gary thinks two diamonds means the fancy hotel.",
  "Two diamonds? That's experts only! One diamond? Still a cliff with a name! Blue? That's the middle one! Green circle! The easiest runs.",
  "And the green run is closed. Of course it is.",
  ['Skis straight past a sliding rabbit, screaming', 'Wrapped around the sign pole', 'Stands on an almost vertical slope, not moving', 'Wobbles down the gentle run beside tiny beginners in helmets (all adults)'],
  'Nothing in the picture gives it away: this one is knowledge', 'North American trail signs: green circle is easiest, blue square harder, black diamond hardest (NSAA; New Hampshire RSA 225-A:23)', 'easy')
P(A, 'Four snowy slopes side by side, seen from the ridge', ['The smooth one', 'The one with a view', 'The gentle one', 'The deep powder'], 3,
  "Four ways down. Three of them could turn into an avalanche. Which one's the safest?",
  "Smooth! Great view! Gentle! Or deep, fresh powder! Look at the snow, Gary. Not at the view!",
  "Smooth? See the long cracks? The view? There's a giant lip of snow above it! Powder? That slope already slid once! Gentle! Slides like it steep.",
  "Gary's slope is fine. The one next door isn't.",
  ['Crack shoots across the snow between his skis', 'Looks up as a huge lip of snow shadows him', 'Stands on a pile of old snow blocks', 'Slides down the gentle slope between scattered trees'],
  'Slope 1: thin cracks. Slope 2: overhanging cornice above. Slope 4: broken blocks at the bottom from an old slide. Slope 3: low angle, nothing above it', 'Most slides start on slopes of 30 to 45 degrees; cracks, recent slides and overhanging snow are warning signs (avalanche.org, Avalanche Canada)', 'hard')
P(A, 'A cloud of snow rolls down behind Gary on his skis, seen from below', ['Race it straight down', 'Hide behind the minibar', 'Yell at it', 'Get off to the side'], 4,
  "Avalanche! It's right behind him! What does Gary do?",
  "Race it straight down! Hide behind the minibar! Yell at it! Or get off to the side! He's fast. Is he that fast?",
  "Race it? It's faster! Hide? It's a minibar, not a mountain! Yell? It doesn't speak Gary! Off to the side! Out of its path!",
  "It took his skis. It left the minibar. Even snow has limits.",
  ['Snow cloud with Gary\'s legs running on top of it', 'Only the minibar and two ski tips stick out of a snow pile', 'Shouts with a hand raised, hair blown flat', 'Shoots sideways into the trees as the snow passes'],
  'The slide has clear edges, with calm trees to the side', "Get off to the side, don't try to outrun it (Avalanche Canada, avalanche.org)", 'medium')
P(A, 'Frozen lake at dusk, four different paths of ice across it', ['Snowy white ice', 'Clear blue ice', 'Gray ice', 'Ice with ducks on it'], 2,
  "No skis, and the only way on is across the lake. Which ice is the strongest?",
  "Snowy white! Clear blue! Gray! Or the ice with ducks on it! The see-through one looks scary, doesn't it?",
  "White? Full of air, about half as strong! Gray? That's melting! Ducks? They weigh two pounds! Clear blue! It's the strongest kind.",
  "But no ice is ever totally safe. Crack. Gary, how heavy is that minibar?",
  ['Ice sags under one boot, rabbit backs away', 'Boot sinks in gray slush', 'Ducks swim, Gary stands knee-deep among them', 'Tiptoes over clear blue ice, fish below looks up at him'],
  'White: bubbles. Gray: wet and slushy. Ducks: open water at the edge. Blue: clear and solid', 'New clear ice is strongest, white ice about half as strong, gray ice unsafe, and no ice is 100% safe (Minnesota DNR, Maine IF&W)', 'hard')
P(A, 'Gary up to his chest in a hole in the ice, minibar floating beside him. His boot prints lead to the hole from one side', ['Back the way he came', 'Forward, the shore is closer', 'Climb on the minibar', 'Float and wait'], 1,
  "He's in! And it's freezing! Which way does Gary get out?",
  "Back the way he came! Forward, the shore's closer! Up on the minibar! Or float and wait! Hurry, he's turning blue!",
  "Forward? Crack! Crack! Crack! The minibar? It rolls! Wait? In that water? Back the way he came! That ice already held him.",
  "Kick your legs, slide up on your belly.",
  ['Breaks the ice in a long line like a small ship', 'Minibar spins like a log, Gary\'s boots in the air', 'Icicles on his moustache, fish looks worried', 'Slides out on his belly beside his own boot prints'],
  'His boot prints show the way he came. The near shore is ahead, with thin gray ice', 'Turn toward the direction you came: that ice held you (Minnesota DNR, US Army Corps of Engineers)', 'hard')
P(B, 'Gary flat on the ice beside the hole', ['Stand up and run', 'Tiptoe', 'Roll', 'Jump'], 3,
  "Speed round! He's out! How does he leave the hole?", "Run, tiptoe, roll, or jump?",
  "Run? Back in! Tiptoe? Still heavy! Jump? Gary, no! Roll! Stay flat, and spread your weight.", "A hut! With a stove, and a spare bathrobe!",
  ['Splash, only a helmet left', 'One foot through the ice', 'New hole shaped like Gary', 'Rolls away like a log, rabbit rolls too'],
  'Cracks around the hole', 'Lie flat and roll away from the hole (Minnesota DNR)', 'medium', 6)
P(B, 'Inside a small wooden fishing hut, stove glowing, Gary\'s bare white fingers', ['Rub them with snow', 'Hold them to the stove', 'Slap them', 'Under his armpits'], 4,
  "His fingers are white and numb! What warms them up?", "Snow, stove, slap them, or armpits?",
  "Snow? Makes it worse! The stove? He can't feel it burn! Slap them? Rude! Armpits! Gentle body heat.", "Then get them checked. Next!",
  ['Two frosty mittens of snow, sad face', 'Mitten smoking on the stove, Gary whistling', 'Rabbit looks away', 'Arms crossed, hands in his armpits, smug'],
  'Stove looks tempting on purpose', "Use body heat such as an armpit. Don't rub with snow, don't use a stove: numb skin burns (CDC, Mayo Clinic)", 'hard', 6)
P(B, 'Same hut, empty cup, snow outside the window', ['Eat snow', 'Melt snow first', 'Lick the icicle', "The fish's water"], 2,
  "He's thirsty, and there's snow everywhere! What now?", "Eat it, melt it, icicle, or the fish's water?",
  "Eat it? Now he's colder! The icicle? He's stuck to it! The fish's water? Excuse me! Melt it first, on the stove!", "The rabbit takes his with a lemon. Goodnight, everyone.",
  ['Shivers with a snow beard', 'Tongue stuck to an icicle', 'Fish glares at him from a half-empty jar', 'Sips from a steaming cup by the stove'],
  'A pot stands on the stove', 'Eating snow lowers body temperature: melt it first (Illinois Extension)', 'medium', 6)
P(C, 'The hut in the evening (shown first), then the same hut next morning from the same angle', ['The kettle', "Gary's mitten", "The fish's scarf", "The rabbit's bow tie"], 4,
  "Look around the hut. Remember it! Now it's morning, and somebody was here. What's missing?",
  "The kettle! A mitten! The fish's scarf! Or the rabbit's bow tie! Three of them only moved!",
  "The kettle? Gary's wearing it! The mitten? The stove's got it! The scarf? Under the bed! The rabbit's bow tie! It's gone!",
  "The rabbit isn't angry. The rabbit's going to find him.",
  ['Kettle on Gary\'s head as he sleeps', 'Mitten hanging on the stove pipe', 'Scarf sticks out from under the bed', 'Rabbit touches his bare neck, one eyebrow up'],
  'Evening picture holds for 3 seconds. In the morning picture all other objects are visible in new places', 'Memory puzzle', 'hard')
P(C, 'Fresh snow outside the hut, four sets of tracks leading away', ['Big paw prints', 'Plain boot prints', 'Star boot prints', 'Ski tracks'], 3,
  "Four sets of tracks! Gary needs to find people. Which ones does he follow?",
  "Big paws! Plain boots! Boots with a star! Or ski tracks! Look where they go, not where they start!",
  "Paws? Those aren't people! Plain boots? That's Gary! He walked in a circle! Ski tracks? Off a cliff! The star boots! Straight to the road!",
  "Remember that star.",
  ['A wolf and Gary look at each other, both surprised', 'Follows his own prints around a tree, waves at himself', 'Ski tracks end in the air, Gary looks down', 'Walks along star prints toward a road sign'],
  'Plain prints form a circle back to the hut and match Gary\'s soles. Ski tracks stop at an edge. Star prints pass a road sign far away', 'Observation', 'hard')
P(C, 'Storm coming back, four places to hide', ['Hole with fresh air', 'Hole with paw prints', 'Under the heavy tree', 'Up on the windy ridge'], 1,
  "The storm's back! He won't reach the road tonight. Where does Gary hide?",
  "Snow cave with a hole in the roof! Cozy cave! Big snowy tree! Or up on the ridge! One's already taken!",
  "Cozy? Prints go in, none come out! The tree? There goes its snow! The ridge? There goes Gary! The one with the hole! It lets fresh air in.",
  "Four in a bed, and the minibar snores.",
  ['Two sleepy eyes open behind Gary', 'Tree drops all its snow, a moustache sticks out', 'Gary flies like a flag, holding the minibar', 'All squeezed in the snow cave, warm light'],
  'Paw prints go into cave 2 and none come out. Tree 3 is bent under snow. Snow blows off ridge 4. Cave 1 has a small hole in the roof', 'Snow shelter out of the wind, with an air hole', 'medium')
P(Z, 'An old pickup truck buried in snow to the windows, keys inside', ['Turn up the heater', 'Clear the tailpipe', 'Seal the windows', 'Honk the horn'], 2,
  "Morning! The road! And a truck, with the keys in it! Before he starts it, what comes first?",
  "Turn up the heater! Clear the tailpipe! Seal the windows! Or honk the horn! Something here is very, very buried.",
  "Heater? Not yet! Seal it up? That's even worse! Honk? Nobody's home! The tailpipe! If snow blocks it, poison gas gets inside.",
  "Ten minutes an hour, window open a crack. Then it ran out of gas.",
  ['Rabbit stops his hand on the heater button', 'Gary tapes the window, fish shakes its head', 'Snow falls off the roof onto him', 'Digs out the tailpipe with a frying pan'],
  'The back of the truck is buried and the tailpipe tip just shows', 'Clear the exhaust pipe before running the engine, open a window a little (National Weather Service, CDC)', 'hard')
P(Z, 'A huge moose stands on the road, ears back', ['Pet it', 'Feed it', 'Stare it down', 'Get behind the truck'], 4,
  "Finally, somebody to talk to! It's a moose, and its ears are back. What now?",
  "Pet it! Feed it! Stare it down! Or get behind the truck! It's not smiling, Gary. That's not a smile!",
  "Pet it? It pets back! Feed it? Now it wants the minibar! Stare it down? He blinked! Behind the truck! Something big and solid.",
  "The moose left with the carrots. The rabbit is furious.",
  ['Gary hangs in a tree by his bathrobe belt', 'Moose with its head in the minibar', 'Nose to nose, Gary sweating', 'Gary, rabbit and jar peek from behind the truck'],
  'Ears laid back, hair up on the neck', 'Give a moose space and get behind something solid like a tree or vehicle; never feed it (Alaska Department of Fish and Game)', 'easy')
P(Z, 'Helicopter over the road, Gary standing in the snow', ['Both arms up', 'One arm up, one down', 'Wave like crazy', 'Snow angel'], 1,
  "A helicopter! They can see him! What tells the pilot he needs help?",
  "Both arms up! One up, one down! Wave like crazy! Or a really good snow angel! He's about to wave!",
  "One up, one down? That means no thanks! Waving? They'll wave back! Snow angel? Nine out of ten! Both arms up, like a Y! Yes, I need help!",
  "They're dropping him at the ski lodge. With the minibar.",
  ['Helicopter turns around, Gary in shock', 'Pilot waves back happily', 'Pilot holds up a card with a 9', 'Stands still, arms in a Y, helicopter lands'],
  'Knowledge puzzle: waving is the tempting wrong answer', 'Both arms up in a Y means yes, I need help; one up and one down means no; do not wave (Parks Canada, Met Office)', 'hard')
P(Z, 'Cozy lodge lounge, an empty spot on the carpet with one wet star print. Four people sit by the fire', ['The chef', 'The ski teacher', 'The waiter', 'The knitting lady'], 3,
  "The minibar's gone! And one of these four was in the hut that night. Who took it?",
  "The chef! The ski teacher! The waiter! Or the lady who's knitting! You've seen this thief before. Well, a bit of him!",
  "The chef? Rubber clogs! The teacher? Ski boots! The knitting lady? Fluffy slippers! The waiter! Star on his boot. And look under that scarf!",
  "He needed a bow tie for work. And a snack.",
  ['Chef holds up a clog, insulted', 'Ski teacher can barely bend his boot', 'Knitting lady shows a slipper, has knitted Gary a hat', 'Waiter\'s scarf falls: the rabbit\'s bow tie'],
  'The star print from puzzle 12 is on the sole of the waiter\'s crossed leg and on the carpet. All soles are visible. The waiter wears a scarf', 'Memory and observation', 'hard')
P(Z, 'Night, Gary and friends on a sled racing down to the village, brakes gone, sharp bend and a shop window ahead', ['Drag his feet', 'Turn uphill', 'Throw out the minibar', 'Close his eyes'], 2,
  "Last ride! The sled to the village. And the brakes just fell off! Last choice. What stops it?",
  "Drag his feet! Turn uphill! Throw out the minibar! Or close his eyes and hope! Don't you look at that minibar, Gary!",
  "Feet? There go the boots! Eyes closed? Wow, a bakery! The minibar? Not this time! Turn uphill! The hill does the braking.",
  "He did it! And he kept the minibar!",
  ['Two smoking boots left behind on the road', 'Sled inside a bakery, everyone covered in flour', 'Everybody holds on to the minibar and glares at the viewer', 'Sled curves uphill and stops softly in front of the bus stop'],
  'A gentle uphill side path beside the road', 'Skiers and sledders lose speed by turning uphill', 'medium')
R = json.load(open(f'{D}/review_changes.json'))   # the growth expert's required changes, 2026-12-29
for p in S:
    for k, v in R.get(str(p['n']), {}).items(): assert k in p, k; p[k] = [x.strip() for x in v.split(' / ')] if k in ('choices', 'pictures') else v
    assert len(p['choices']) == 4 and len(p['pictures']) == 4, p['n']
O = dict(id='long004-gary-ski', title='Trapped on a Frozen Mountain. Can You Save Gary? 18 Choices, 5 Lives', format='16:9 long, 3D look', voice='RVdyKCVrUbml5wWND689', voice_model='eleven_v4, fast, excited, 1.12x',
  character="Gary: about 50, tall and skinny, big brown moustache, grey temples. ONE outfit for the whole video: white ski helmet with black goggles pushed up, pale yellow bathrobe over dark blue long underwear (arms and legs covered), red mittens, brown lace-up snow boots with plain soles. Bare hands only in puzzle 9. Minibar: small, white, one shelf of tiny bottles, no door. Rabbit: white, black bow tie (gone from puzzle 11 to 17). Fish: round, yellow, in a wide glass jar with a small red scarf around the neck of the jar.",
  why_this_outfit='Mittens, boots and a helmet avoid most of the finger, toe and hair mistakes of the first Gary video.',
  rules='A picture for every wrong choice, painted from the question picture (same objects, place, light and weather). Nobody gets hurt. Every clue visible from the first second. All four choices are named in the first 5 seconds of a 10 second timer. A new picture every 3 seconds or faster.',
  thumbnail='Text: WHICH ROPE? Gary hangs off a snowy cliff hugging the minibar, four thick coloured ropes with numbers above him.',
  pinned_comment="Which one got you? And be honest: did you see the star?",
  puzzles=S, lives_cards=[5, 10, 13], lives_card_text='How many lives left? (no full hearts shown)',
  outro="So, how many lives have you got left? All five? Then watch the hut again. You missed something. Gary's safe, he's warm, and he's booked something nice and calm. A camping trip. In bear country.",
  outro_pictures=['On the bus home: everyone asleep, rabbit wearing his bow tie again', 'A tent with a huge shadow behind it, minibar in front'],
  easter_egg='In the evening picture of puzzle 11, the waiter is outside the hut window with his scarf. That is what the outro refers to.')
X = R['All puzzles']; O.update(outro=X['outro'], pinned_comment=X['pinned_comment'], thumbnail=X['thumbnail'], easter_egg=X['easter_egg'], lives_cards=[5, 12, 16], reviewed='insights/reviews/long004-gary-ski.md, all required changes applied 2026-12-29')
c = O['character']; i = c.index('Rabbit: '); j = c.index('Fish: '); O['character'] = c[:i] + X['character+, replace the rabbit sentence'] + ' ' + c[j:] + ' ' + X['character+, add']
json.dump(O, open(f'{D}/script.json', 'w'), indent=1, ensure_ascii=False); bad = 0; T = 0
for p in S:
    s = (len(p['setup']) + len(p['reveal']) + len(p['bridge'])) / 15 + p['timer_seconds'] + .8; T += s; p['estimated_seconds'] = round(s, 1); lim = 120 if p['timer_seconds'] == 10 else 55
    if len(p['timer']) > lim: bad += 1; print('timer too long', p['n'], len(p['timer']))
    if len(p['setup']) / 15 + p['timer_seconds'] > 17.6: print('answer comes late', p['n'], round(len(p['setup']) / 15 + p['timer_seconds'], 1))
T += len(O['outro']) / 15 + 3 * 2.3 + 11; O['estimated_length'] = f'{int(T // 60)}:{int(T % 60):02d}'; json.dump(O, open(f'{D}/script.json', 'w'), indent=1, ensure_ascii=False)
from collections import Counter
print(len(S), O['estimated_length'], 'answers', [p['answer'] for p in S], Counter(p['answer'] for p in S), Counter(p['difficulty'] for p in S), 'characters', sum(len(p[k]) for p in S for k in ('setup', 'timer', 'reveal', 'bridge')) + len(O['outro']))
