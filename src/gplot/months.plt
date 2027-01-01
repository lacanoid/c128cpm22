# Rain and warmth in a year (the numbers are made up)
set title "A year of weather"
set xlabel "month"; set grid
set xrange [0.5:12.5]
plot "MONTHS.DAT" using 1:2 with boxes title "rain, cm", \
   "MONTHS.DAT" using 1:3 with linespoints title "degrees"
