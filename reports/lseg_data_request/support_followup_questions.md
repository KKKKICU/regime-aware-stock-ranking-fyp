# Follow-up questions for LSEG support (send after their first reply)

Use as one chat message. Delete any question their first reply already answered.

---

Hi, thanks for your earlier help. I ran some test extractions and have a few follow-up questions:

1. For quarterly fundamentals, I'm using ReportingState=Orig. Does TR.F.OriginalAnnouncementDate give
   the date each quarter's figures were first made public, and is the time in UTC?
2. If that date is missing for some quarters, is there another field for the filing or publication
   date (for example .calcdate, or AlignType=PrelimDate)?
3. Can TR.NumEstRevisingUp and TR.NumEstRevisingDown be pulled as a monthly history back to 2007? If
   not, is there another field for historical up/down revision counts?
4. Requesting .SPX constituents with TR.IndexConstituentRIC at 2010-12-31 returned NULL, but 2015
   worked. Should I use the chain form 0#.SPX(2010-12-31) instead? How far back does it go?
5. GICS sector is NULL for delisted RICs like ABMD.OQ^L22. Is there a field for their last sector, or
   should I use TRBC? Is there any dated history of sector changes?
6. Please confirm these field codes: number of EPS estimates, EPS standard deviation, revenue
   consensus mean, revenue actual, and the TR.F codes for gross profit, common equity, total debt,
   cash from operations and capital expenditure.
7. Are short interest and 30-day implied volatility history included in our subscription? From
   what year?
8. Is there a limit on how many rows or cells I can download per request or per day in the Excel
   add-in?
9. Can I keep the extracted data on my own laptop, and publish summary tables and charts (not raw
   data) in my thesis?

Thank you!
