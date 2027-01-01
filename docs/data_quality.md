# Training data quality: FineWeb-2 cleaning checks

Scope: training-data collection only. The final test set is collected and checked separately.
Each row is a sentence marked usable or not usable. Mixed-language sentences count as usable.

| Cleaning version | Check | Cebuano usable | Waray usable | Independence |
|---|---|---|---|---|
| 1 | First 50 rows | 45/50 | 49/50 | Partly the same pages used to design the rules |
| 1 | Last 30 rows | 25/30 | 26/30 | Pages not in the earlier sample |
| 2 | Websites not reviewed before | 36/50 | 38/50 | Fresh |
| 3 | Cebuano: unreviewed websites; Waray: unmarked rows of the version 2 file | 37/50 (74%) | 47/50 (94%) | Cebuano fresh; Waray NOT independent |

Target: 45/50 (90%). Version 3 Cebuano did not meet it. Rule changes stopped after version 3.

## Known limitations
- 13 of 50 Cebuano sentences (26%) were rejected in the fresh check: mainly broken machine translation, incomplete extracts and advertisements.
- The Waray score is optimistic: the rows had been seen and influenced which websites were blocked.
- Apparent machine-translated websites supply Cebuano sentences, including some marked usable.
- FineWeb-2 appears to have few Waray websites with usable text (a third run found no new ones). S-Waray is underrepresented.
- The language filter relies on common function words, so very short or heavily mixed text is underrepresented.
- Sentence labels include AI-assisted judgments. They are not independent human verification. Native-speaker review is still needed.
- Samples are small (30 to 50 rows), so each percentage has a wide margin of error.

## Waray sources from HPLT 2.0 (sentence check, up to 5 per website)

Result: 100 sentences checked; 85 usable, 12 not usable, 3 unsure. Of the usable ones, 58 H, 25 S, 2 unclear.
Labeling: AI-assisted (ChatGPT), checking the supplied sentences and two websites. No native-speaker validation.

- Keep for training, mostly H: medjugorje.org, isumat.com, bomboradyo.com, archives.pia.gov.ph, borongandiocese.org, tacloban.gov.ph, catbalogan.gov.ph, iamd1.wordpress.com, rmn.ph, news.pia.gov.ph, ueliserio.work, sagupasb.wordpress.com, theprwcblogs.blogspot.com
- Keep for training, with S: northernsamar.gov.ph, zamboangajournal.blogspot (both addresses count as one source), sanroque-nsamar.gov.ph (caution), calbayogjournal.com, warayblogger.com
- On hold: pamughaton.wordpress.com (language and variety uncertain)
- Left out: unicode.org (garbled translation)

Reuse rights for these websites have not yet been verified. Do not redistribute their text.
Five sentences per website is too few to estimate a website's error rate.