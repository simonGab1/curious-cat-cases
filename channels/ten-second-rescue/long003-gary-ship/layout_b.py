"""Puzzles 13-18, see layout_a.py."""
from layout_a import z
dark = [.72, .76, .82, 1.8]
B = {
 13: dict(mood='sea', bar=1, look=False, labels=['Whistle','Small mirror','Flashlight','Dance'], obj=[[.43,.60,2.3],[.47,.58,2.3],[.49,.60,2.3],[.39,.4,1.6]], setup=[["It's",'scene',z(.65,.27,2.2,2.6)],['How','scene',z(.38,.25,1.8)]],
          timer=['whistle','little','flashlight','Or'], late=[["It's",'scene',z(.60,.2,1.28)]], rev=[['Whistle',1],['Flashlight',3],['dance',4],['mirror',2]], fx={'1':'boing','3':'sad','4':'sad','2':'flash'}, sway=.3,
          after=[['sunlight','2',z(.52,.28,1.8,2.1)]], bridge=[[None,'2',z(.74,.62,2.0)],['And','p14_scene',z(.6,.3,1.05,1.25)]], foc={'1':[.35,.4],'2':[.35,.35],'3':[.32,.35],'4':[.40,.3]}),
 14: dict(mood='storm', bar=1, look=False, open='splash', labels=['Turn sideways','Umbrella sail','Stand up','Nose into the waves'], obj=[[.4,.72,1.6],[.25,.4,1.6],[.24,.5,2.0],[.6,.62,1.7]], setup=[['Waves','scene',z(.7,.35,1.4,1.6)],['What','scene',z(.24,.5,2.0)]],
          timer=['Turn','Sail','Stand','Or'], late=[['Quick','scene',z(.24,.48,2.3)]], rev=[['Sideways',1],['Umbrella',2],['Brave',3],['Nose',4]], fx={'1':'splash','2':'fall','3':'bonk'}, sway=1.6, rain=['scene','1','2','3','4'], grade={'1':dark,'2':[.9,.92,.96,1.2],'3':dark,'4':[.88,.9,.95,1.35]},
          after=[['everybody','4',z(.58,.45,1.7)]], bridge=[[None,'4',z(.5,.45,1.3)],['island','p15_scene',z(.6,.45,1.0,1.2)]], foc={'1':[.34,.65],'2':[.48,.35],'3':[.62,.25],'4':[.56,.42]}),
 15: dict(mood='sea', obj=[[.11,.58,2.1],[.33,.58,2.1],[.645,.50,1.9],[.89,.52,1.9]], badge=[[.10,.53],[.40,.53],[.645,.27],[.885,.35]], setup=[['Four','scene',[.2,.5,1.5,.8,.5,1.5]]], timer=["One's","Two's","Three's","Four's"],
          late=[['Look','scene',z(.40,.72,2.0)]], rev=[['Paradise',2],['waterfall',3],['cave',4],['Pebbles',1]], fx={'2':'bonk','3':'splash','4':'sad'}, after=[["nobody's",'1',z(.55,.25,1.8)]], bridge=[[None,'1',z(.86,.73,2.1)],['Moment','1',z(.25,.72,2.0)]],
          foc={'1':[.55,.25],'2':[.40,.25],'3':[.37,.25],'4':[.28,.35]}),
 16: dict(mood='sea', bar=1, look=False, obj=[[.55,.38,1.9],[.40,.75,1.7],[.30,.7,1.4],[.15,.62,1.6]], setup=[["Gary's",'scene',z(.61,.35,2.1)],['How','scene',z(.5,.6,1.35)]], timer=['One','Two','Three','Or'],
          late=[['Which','scene',z(.86,.6,2.0)]], rev=[['One',1],['Two',2],['Gigantic',4],['Three',3]], fx={'1':'sad','2':'pop','4':'boom'}, after=[['known','3',z(.5,.55,1.7)]], bridge=[[None,'p17_scene',z(.35,.45,1.2)]],
          foc={'1':[.32,.42],'2':[.43,.35],'3':[.49,.48],'4':[.43,.45]}),
 17: dict(mood='sea', obj=[[.123,.42,2.4],[.497,.42,2.4],[.847,.42,2.4]], badge=[[.123,.27],[.497,.235],[.847,.305]], setup=[['Which','scene',z(.35,.4,1.7)]],
          timer=['One','Two','Three'], pre=[['Ships','scene',z(.497,.42,2.4,2.6)]], late=[["Who's",'scene',z(.36,.4,1.7)]], rev=[['One',1],['Three',3],['Two',2]], fx={'1':'sad','3':'sad'},
          lights={'scene':[[.123,.415,[255,40,30],30],[.483,.415,[40,255,110],26],[.511,.415,[255,40,30],26],[.497,.365,[255,250,235],15],[.847,.415,[40,255,110],30]], '2':[[.395,.30,[40,255,110],46],[.605,.30,[255,30,25],46]]}, flip=['1','3'],
          after=[['If','scene',z(.497,.42,2.5,2.8)],["you're",'2',z(.5,.35,1.7)]], bridge=[[None,'2',z(.32,.42,1.9)],['One','p18_scene',z(.5,.4,1.0,1.2)]], foc={'1':[.68,.4],'2':[.35,.42],'3':[.60,.4]}),
 18: dict(mood='sea', obj=[[.595,.42,2.3],[.50,.57,2.4],[.42,.50,2.2],[.625,.68,2.1]], badge=[[.645,.42],[.505,.67],[.42,.53],[.69,.71]], setup=[['Gary','scene',z(.41,.35,2.0)],['Last','scene',z(.52,.24,2.4)],['Does','scene',z(.5,.5,1.3)]],
          timer=['rabbit','fish','life','no'], late=[['Five','scene',z(.52,.22,2.6,2.9)]], rev=[['rabbit',1],['fish',2],['life',3],['minibar',4]], fx={'1':'bonk','2':'sad','3':'fall'}, sway=.8, tail=.5,
          after=[['go','4',z(.27,.78,2.0)],['He','4',z(.62,.35,1.5)],["He's#2",'4',[.5,.5,1.35,.5,.5,1.0]]], foc={'1':[.5,.45],'2':[.46,.45],'3':[.47,.75],'4':[.65,.3]}),
}
