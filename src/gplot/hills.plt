# HILLS.PLT - GPLOT HILLS shows a few of GPLOT's plots; a key goes on
set title "Two hills"
set isosamples 20
splot [-3:3][-3:3] exp(-(x-1)**2-(y-1)**2) + \
   0.6*exp(-(x+1)**2-(y+1)**2)
pause -1
set title "Temperature in January"
set xlabel "day"; set ylabel "degrees"; set grid
plot [1:31] "DAYS.DAT" with linespoints title "measured", \
   -1.5+0.12*x title "trend"
pause -1
reset
set title "Waves that add up"
s(n,x) = sin(n*x)/n
plot [0:2*pi] s(1,x), s(1,x)+s(3,x), s(1,x)+s(3,x)+s(5,x)
