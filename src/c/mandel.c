/* MANDEL.C - the Mandelbrot set in the C128's low-res graphics: 160 x 100
   pixels, 16 colours. It needs a VDC with 64K (HELP LOWRES).
   About three minutes; a key ends it.

   There are no floating point numbers here and not a single multiplication
   in the loop: 1 is 128, and squares come from a table. 2xy is
   (x+y)*(x+y) - x*x - y*y. */
#include <stdio.h>

#define ONE 128
#define MAX 16			/* tries for each pixel */

int sq[4 * ONE + 1];		/* sq[n] = n * n / ONE */
char row[161];

main()
{
	int x, y;

	squares();
	printf("\33V1");		/* low-res on, black */
	for (y = 0; y < 50; y++) {
		line(160 - (y * 16 + 8) / 5);
		draw(y);		/* the lower half is the same */
		draw(99 - y);
		if (key())
			break;
	}
	while (!key())
		;
	printf("\33V0");		/* the text again */
}

squares()			/* n*n is the sum of 1, 3, 5, ... */
{
	int n, q, r;

	q = r = 0;
	for (n = 0; n <= 4 * ONE; n++) {
		sq[n] = q;
		r += n + n + 1;
		while (r >= ONE) {
			r -= ONE;
			q++;
		}
	}
}

/* global variables: BDS C is faster with those */
int cx, x, y, x2, y2, s;
char *colours, *p, n;

line(cy)			/* row[]: a digit '0' - '?' is a pixel */
int cy;
{
	int px;

	colours = "2236675554<=?>9;";
	p = row;
	for (px = 0; px < 160; px++) {
		cx = px * 12 / 5 - 290;
		x = y = 0;
		for (n = 0; n != MAX; n++) {
			if ((x2 = x) < 0) x2 = -x2;
			if (x2 > 2 * ONE) break;
			if ((y2 = y) < 0) y2 = -y2;
			if (y2 > 2 * ONE) break;
			x2 = sq[x2];
			y2 = sq[y2];
			if ((s = x + y) < 0) s = -s;
			x = x2 - y2 + cx;
			y2 += x2;			/* x*x + y*y */
			if (y2 > 4 * ONE) break;
			y = sq[s] - y2 + cy;
		}
		*p++ = n == MAX ? '0' : colours[n];
	}
}

draw(y)
int y;
{
	int x;

	out(27); out('='); out(' ' + y); out(' ');
	for (x = 0; x < 160; x++)
		out(row[x]);
}

out(c)				/* BDOS function 6: straight to the screen */
int c;
{
	bdos(6, c);
}

key()				/* the key pressed, 0: none */
{
	return bdos(6, 0xff) & 0xff;
}
