# Curious Cat Cases: painted scene template

Fill {SCENE} with one or two sentences: place, time, the 3-5 objects that matter. Everything
else stays fixed so every episode shares one look and every plate splits cleanly.

```
Painted storybook illustration, vertical 9:16 background plate for an animated short. {SCENE}
Rich gouache and digital painting texture, soft visible brush strokes, cozy but mysterious mood,
warm gold lamplight accents against cool teal and indigo shadows, cinematic lighting, high detail.
Composition: the scene fills the frame; in the near foreground, a narrow ledge, railing, sill or
desk edge crosses the frame just below the middle with a short clear stretch where a small
character could sit, and the scene stays visible below and around it (it must not become a big
blank surface); distinct foreground, middle and background depth layers.
No people, no animals, no text, no lettering.
```

Why the composition line: the splitter (split_auto.py) needs a real depth jump between the
foreground and the rest, and Hex needs a flat top edge to sit on. "Bottom 15% empty" keeps the
captions clear.

## Painter
Seedream 5.5 (ByteDance, BytePlus ModelArk API), 9:16 at 1.5K (~1152x2048), ~$0.02/image.
Chosen 2026-12-10 over GPT Image 2.6 Sunburst (~$0.04) and Nano Banana 2.1/3 after a
side-by-side lamp-room test. Test image: assets/bg/lamp_seedream.png.
