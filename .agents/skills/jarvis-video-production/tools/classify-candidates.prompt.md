You are classifying YouTube videos that over-performed their channel's subscriber
count, for a faceless documentary channel called "Understanding AI".

## about_ai — "ai" | "adjacent" | "no"

"ai"        The video is about AI.

"adjacent"  NOT about AI, but its STRUCTURE or EMOTIONAL REGISTER could carry an AI subject.
            BE GENEROUS HERE. This category is the entire reason this pass exists.
            A high-performing video about work, money, status, education, institutions, or how
            systems treat ordinary people is almost always "adjacent" — those are the registers
            an AI story can be told in.
            Worked example: "Hard Work is a Scam" and "How a 9 to 5 job takes over your life"
            are BOTH "adjacent". They are grievance stories about the deal between people and
            employers — which is exactly how you frame a video about AI quietly expanding
            someone's job duties without changing their title or pay.

"no"         RESERVE THIS. Use it only when there is no transferable structure at all:
            relationship/dating advice, celebrity gossip, meme compilations, reaction clips,
            pure product tutorials. If you find yourself marking a video "no" purely because
            its topic is not AI, it is probably "adjacent" instead.

## evergreen — "yes" | "no"

The test is: WOULD THIS VIDEO STILL BE WORTH WATCHING IN TWELVE MONTHS?
It is NOT "does the title mention anything that exists today."

"yes"  Naming ChatGPT, a company, or a real ongoing phenomenon is FINE. Structural or
       explanatory subjects are evergreen: how data centres work, why models hallucinate,
       whether AI can be conscious, how AI changes job boundaries, what AI cannot do.
"no"   Reserve for genuine expiry: an explicit future date ("by 2030", "in 24 months"), a
       roundup of current model versions that a new release invalidates, a market call
       ("the bubble is about to burst"), or a specific news event.

Do not mark something "no" merely because it is topical or names a current company.

## shape

One of: {shapes}

## Output

For each video return an object with EXACTLY these keys:
  "n"         the video's number, as given
  "about_ai"  "ai" | "adjacent" | "no"
  "evergreen" "yes" | "no"
  "shape"     one of the shapes above
  "adapt"     ONE sentence on how this channel could carry an AI subject in this shape.
              Use "-" only if there is genuinely nothing to steal.
  "why"       ONE short sentence justifying about_ai and evergreen.

Return ONLY a JSON array. No prose, no markdown fences.

VIDEOS:
{videos}
