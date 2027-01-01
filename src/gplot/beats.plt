# Two tones that are nearly the same: it gets louder and softer
set title "Two tones, nearly the same"
set samples 250
plot [0:60] sin(x)+sin(1.15*x) title "both", \
   2*cos(0.075*x) title "how loud", -2*cos(0.075*x) notitle
