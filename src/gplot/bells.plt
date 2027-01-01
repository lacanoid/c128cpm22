# The bell curve, wide and narrow
set title "The bell curve"
set xlabel "x"; set ylabel "how often"; set grid
g(x,s) = exp(-0.5*(x/s)**2)/(s*sqrt(2*pi))
plot [-5:5] g(x,0.6), g(x,1), g(x,2)
