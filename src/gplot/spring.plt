# A weight on a spring comes to rest
set title "A weight on a spring"
set xlabel "seconds"; set ylabel "cm"; set grid
set samples 200
plot [0:12] 8*exp(-x/4)*cos(4*x) title "the weight", \
   8*exp(-x/4) title "how far at most"
