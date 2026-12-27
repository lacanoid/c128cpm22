/* LIFE.C - Conway's Life in 40 columns; a key ends it.
   A cell with 2 or 3 neighbours lives on, an empty place with 3 gets one.
   Shows: arrays, pointers, the cursor, reading the keyboard at once.

   near[] keeps how many neighbours each place has, so only the places that
   change cost time, and only they are drawn. */
#include <stdio.h>

#define W 40		/* the columns, with an empty edge; 80 is slower */
#define H 25
#define SIZE 1000	/* W * H */

char live[SIZE], near[SIZE], old[SIZE];

main()
{
	int x, y, n, seed;

	printf("Life. Press a key to start, and another to stop. ");
	for (seed = 1; !key(); seed++)
		;
	srand(seed);
	setmem(live, SIZE, 0);
	setmem(near, SIZE, 0);
	out(26);				/* clear the screen */
	for (y = 1; y < H - 1; y++)
		for (x = 1; x < W - 1; x++)
			if (rand() % 4 == 0)
				flip(x, y);
	n = 0;
	while (!key()) {
		step();
		n++;
	}
	at(0, H - 1);
	printf("%d generations\n", n);
}

/* one generation; its variables are global: BDS C is faster with those */
char *o, *l, n;
int x, y;

step()
{
	movmem(near, old, SIZE);		/* as it was before */
	for (y = 1; y < H - 1; y++) {
		o = old + y * W + 1;
		l = live + y * W + 1;
		for (x = W - 2; x; x--) {
			if ((n = *o++) == 3) {
				if (!*l)
					flip(W - 1 - x, y);
			} else if (*l)
				if (n != 2)
					flip(W - 1 - x, y);
			l++;
		}
	}
}

/* a cell is born or dies: tell its neighbours, and draw it */
flip(x, y)
int x, y;
{
	char *n, d;
	int p;

	p = y * W + x;
	d = live[p] ? -1 : 1;
	live[p] = !live[p];
	n = near + p - W - 1;
	*n++ += d;	*n++ += d;	*n += d;
	n = near + p - 1;
	*n += d;	n += 2;		*n += d;
	n = near + p + W - 1;
	*n++ += d;	*n++ += d;	*n += d;
	at(x, y);
	out(live[p] ? 'O' : ' ');
}

at(x, y)			/* the cursor, as an ADM-3A */
int x, y;
{
	out(27);
	out('=');
	out(' ' + y);
	out(' ' + x);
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
