/* SNAKE.C - eat the numbers, don't bite yourself or the wall.
   The cursor keys (or h j k l) turn, Q ends. It also fits 40 columns.
   Shows: a small game: a loop that never waits for the keyboard. */
#include <stdio.h>

#define W 38		/* the field, with its wall */
#define H 22
#define SIZE 836	/* W * H */
#define DELAY 150	/* smaller is faster */

char field[SIZE];	/* ' ' empty, '#' wall, 'o' snake, '1' - '9' food */
int body[SIZE];		/* where the snake is, a ring: tail ... head */
int head, tail, grow, score;

main()
{
	int dir, new, i, k, speed;
	char c;

	printf("Snake: the cursor keys, Q ends. Press a key. ");
	for (i = 1; !key(); i++)
		;
	srand(i);
	wall();
	head = tail = score = 0;
	grow = 4;
	dir = 1;
	body[0] = H / 2 * W + W / 2;
	put(body[0], 'o');
	food();
	speed = DELAY;
	for (;;) {
		for (i = 0; i < speed; i++)
			if (k = key())
				dir = turn(k, dir);
		new = body[head] + dir;
		c = field[new];
		if (c == '#' || c == 'o')
			over();
		if (++head == SIZE)
			head = 0;
		body[head] = new;
		put(new, 'o');
		if (c != ' ') {
			grow += c - '0';
			score += c - '0';
			show();
			food();
			if (speed > 40)
				speed -= 5;
		}
		if (grow)
			grow--;
		else {
			put(body[tail], ' ');
			if (++tail == SIZE)
				tail = 0;
		}
	}
}

turn(k, dir)			/* the direction after key k: not right back */
int k, dir;
{
	int new;

	switch (k) {
	case 5:  case 'k':	new = -W;	break;
	case 24: case 'j':	new = W;	break;
	case 19: case 'h':	new = -1;	break;
	case 4:  case 'l':	new = 1;	break;
	case 3:  case 'q': case 'Q':
		over();
	default:
		new = dir;
	}
	return new == -dir ? dir : new;
}

wall()
{
	int i;

	out(26);
	setmem(field, SIZE, ' ');
	for (i = 0; i < W; i++) {
		put(i, '#');
		put(SIZE - W + i, '#');
	}
	for (i = 1; i < H - 1; i++) {
		put(i * W, '#');
		put(i * W + W - 1, '#');
	}
	show();
}

food()				/* a number at an empty place */
{
	int p;

	do
		p = rand() % SIZE;
	while (field[p] != ' ');
	put(p, '1' + rand() % 9);
}

show()
{
	at(0, H);
	printf("Score %d ", score);
}

over()
{
	at(0, H);
	out(7);
	printf("Score %d. The end.\n", score);
	exit();
}

put(p, c)			/* c at place p, in memory and on the screen */
int p;
char c;
{
	field[p] = c;
	at(p % W, p / W);
	out(c);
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
