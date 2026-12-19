# Air Cargo Fleet Optimization

Data taken from: https://transtats.bts.gov/TableInfo.asp?gnoyr_VQ=FJE
How does scheduling cargo from two nodes actually work? This project compares 11 Dubai to U.S routes and minimizes the flight costs + penalties for unused cargo.
The model uses August 2026 data, and the output gave an optimal cost of $58.4 million (modelled amount) but only carrying ~60.5% of the cargo.

# Run
python -m pip install pandas gurobipy
python "air cargo.py"
