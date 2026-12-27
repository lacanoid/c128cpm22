/* SIEVE.C - the primes up to SIZE, ten rounds (Byte's benchmark's way) */
#include <stdio.h>

#define SIZE 8190

char flags[SIZE + 1];

main()
{
	int i, k, prime, count, round;

	printf("10 rounds\n");
	for (round = 1; round <= 10; round++) {
		count = 0;
		setmem(flags, SIZE + 1, 1);
		for (i = 0; i <= SIZE; i++)
			if (flags[i]) {
				prime = i + i + 3;
				for (k = i + prime; k <= SIZE; k += prime)
					flags[k] = 0;
				count++;
			}
	}
	printf("%d primes\n", count);
}
