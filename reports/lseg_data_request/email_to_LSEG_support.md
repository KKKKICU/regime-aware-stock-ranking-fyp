Subject: Data coverage and entitlement check for a university research project (Workspace, Excel add-in)

Hello,

I am a final-year student at [University name] using LSEG Workspace through the university's subscription ([account / UUID if known]). My project studies US large-cap stocks (S&P 500 and Nasdaq-100 constituents, including companies that have since left the index or been delisted). I extract data with the Workspace Excel add-in (RDP.Data). Before my next session at the terminal, could you confirm the following?

1. Which of these datasets does our subscription include, and from what date does history start for US stocks?
   a. I/B/E/S estimates: monthly history of consensus EPS (FY1 and FY2), number of estimates, and numbers of upward and downward revisions.
   b. I/B/E/S actuals: quarterly reported EPS, the consensus just before each report, and the report (announcement) date.
   c. Company fundamentals: revenue, gross profit, operating income, total assets, common equity and operating cash flow, quarterly and annual.
   d. Dividend history: ex-date and gross amount per share.
   e. GICS sector and industry group, including any dated history of changes.
   f. Total-return indices: S&P 500 and Nasdaq-100. Are .SPXTR and .XNDX the right RICs? TR.TotalReturn on .SPX and .NDX returned no values for me.
   g. Optional: StarMine scores and short interest.

2. Index membership history: how far back are .SPX and .NDX constituent lists (TR.IndexConstituentRIC) and joiner/leaver records (TR.IndexJLConstituentChangeDate) available? My earlier requests started in 2015, so I don't know whether earlier history exists.

3. Point-in-time values:
   a. If I request TR.EPSMean with Period=FY1, Frq=M and a past SDate, does each monthly value show the consensus as it stood on that date?
   b. Are fundamentals returned as first reported or as later restated? Is there a field for the date each figure was first published?

4. Delisted companies: do estimates, fundamentals and dividends return history for delisted RICs (for example ABMD.OQ^L22 or AABA.OQ^J19)?

5. Price adjustment: is TR.PriceClose adjusted for splits only, or also for dividends? Is there a field for a dividend-adjusted (total return) price for individual stocks?

6. Field codes: please confirm the correct Data Item Browser codes for 1a–1d.

7. Limits and terms:
   a. Are there limits on request size or daily download volume in the Excel add-in?
   b. Does the academic licence allow me to store the extracted data on my own computer, and to publish aggregate results (tables and charts, not raw data) in my thesis?

A short reply covering which items are included and their start dates would already help a lot. Thank you.

Kind regards,
[Your name]
[Student ID, course, university]
[Supervisor name, if useful]
