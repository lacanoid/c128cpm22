# A stone in the water
set title "A stone in the water"
set isosamples 26; set view 50,30
set zrange [-0.4:1]
r(x,y) = sqrt(x*x+y*y)+0.001
splot [-9:9][-9:9] sin(r(x,y))/r(x,y)
