Heather Season

Knittable winter sweaters, designed with AI. Team Vanguard, WeMakeDevs × AWS, December 2026

The problem

You see a sweater you love, or you imagine one for someone you love. Then you get stuck. Turning that idea into a real knitting pattern takes a lot of maths. You need stitch counts for the right size. The motif has to repeat evenly around the body. Stitches are wider than they are tall, so shapes get squashed unless you correct for it. And if you get one number wrong, you only find out after days of knitting.

AI image tools don’t really help here. They make lovely sweater pictures, but you can’t knit most of them. We wanted the fun of an AI designer and the safety of a real pattern.

What we built

Heather Season makes a full, knittable sweater pattern in a few seconds. There are two ways to start.

•Surprise me. You answer a short personality quiz about who the sweater is for. The app picks a style, a colour palette and a motif, and tells you why it chose each one.

•Customise and Studio. You pick everything yourself: who it’s for, the size (or your own measurements), the neckline, the colours, the motif and the difficulty level.

Either way, you get a live preview drawn to the real stitch counts, a colour chart, row-by-row instructions, and an AI photo of how the sweater could look. You can share any design with one link. There are also some small knitting calculators, for example for working out your gauge.

How it works

The heart of the app is the knitting engine. It’s plain Python with no AI inside, so it always gives the same, exact answer.

•It uses standard size charts from the Craft Yarn Council, from baby sizes up to adult 5XL, or your own measurements.

•It knows two kinds of sweater. One is a round-yoke sweater knitted from the top down, with the pattern in a ring around the yoke (the “yoke” is the round part across the shoulders). The other is a drop-shoulder sweater knitted in flat pieces, where the design is stitched on afterwards and can go on the chest, the back, the sleeves and so on.

•It fits the motif so it repeats a whole number of times, and stretches it so it doesn’t look squashed.

•It checks the pattern can really be knitted. For example, beginners never get long “floats” (long loose strands of yarn carried behind the work). If a design won’t work, it says why in plain words instead of giving you a broken pattern.

The AI does the creative part, and the engine checks everything the AI makes. That’s the main idea of the project: AI suggests, the engine decides.

•Amazon Nova 2 Lite turns quiz answers into a small motif, and draws a picture when you type an idea like “a sleepy fox”. The site turns that drawing into stitches.

•Stability AI’s Control Structure model makes the AI photo. It uses our preview as a guide for the shape. For drop-shoulder sweaters in Surprise me, the photo designs the motif and we trace that exact motif into the chart, so the photo and the pattern match.

Whatever the AI makes, the engine checks it before you see a pattern.

Where AWS fits

The whole app is serverless. That means there are no servers running all day, so it costs almost nothing when nobody is using it.



How Heather Season runs on AWS

•AWS Amplify hosts the website (React).

•Amazon API Gateway is the front door for every request from the site.

•AWS Lambda runs the knitting engine and the AI calls. It’s written in Python and set up with AWS SAM, so one file describes all of it.

•Amazon DynamoDB stores shared designs, so a share link opens the same sweater for anyone.

•Amazon Bedrock gives us the AI models (Nova 2 Lite and Stability AI).

Testing

We checked every change before deploying it, including changes from teammates. There are 947 backend tests (the engine maths, 300 random quizzes, every API route and the AI replies) and 18 website tests. We also ran lint and type checks, and a smoke test of 14 checks against the live API. The last run passed all 14.

What was hard

•Models getting retired. Halfway through, Stability’s text-to-image models on Bedrock were marked “Legacy” and one stopped working for us. So we moved the motif drawing to Nova 2 Lite, which writes the picture as SVG code (a picture made of shapes), and the website turns it into stitches.

•The photo not matching the pattern. At first the AI photo showed a different motif from the chart. Now, for drop-shoulder sweaters, we take the motif straight from the photo. We also tell the AI which side of the sweater to show and how big the motif really is.

•Messy AI drawings. Sometimes the AI drew an outline instead of a solid shape, or a motif that was nearly empty. We added retries, gave the AI clearer targets, and fill in outline drawings before turning them into stitches.

•A slow site. The preview froze for a second on every change. We fixed it by drawing the knit texture once and repeating it.

Limits and what’s next

Every AI photo is labelled “AI photo for inspiration. Your exact pattern is the chart.” The prompts ask for original designs, with no logos or famous characters. We only store designs people choose to share, with no accounts or personal details.

Some things aren’t there yet. The Stability photo model is marked Legacy, so we’ll need to move to a newer one. On round-yoke sweaters the photo only roughly follows the pattern. The AI drawing still fails now and then, and the app falls back to one of our own hand-drawn motifs when it does. Next, we’d like to take the motif from the photo for round yokes too, add more garments like cardigans and hats, and let people save their designs.

AI tools we used

•Claude (Anthropic), for writing and reviewing code, tests, debugging, reviewing teammates’ changes, and drafting this writeup.

Everything the AI wrote went through our tests before we deployed it.

Team and links

Team Vanguard: Harsitha Senthilkumar (team lead: backend, knitting engine, AWS, testing), Shanjana Priya K ( design, content and demo video), Varshni Kannan (website).

•Live site: [https://vanguard-heather-season.amplify.app/]

•Demo video: [https://youtu.be/xcayVc9EGIo]

•Code: https://github.com/Harsithasenthilkumar/vanguard-heather-season



