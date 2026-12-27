/* GUESS.C - guess the number: input, numbers from text, chance.
   The simplest one to begin with: change it! */
#include <stdio.h>

#define MAX 100

main()
{
	char line[MAXLINE];
	int number, guess, tries;

	printf("I think of a number from 1 to %d.\n", MAX);
	srand1("Press RETURN when you are ready. ");
	getchar();
	number = rand() % MAX + 1;
	tries = 0;
	do {
		printf("\nYour guess? ");
		gets(line);
		guess = atoi(line);
		tries++;
		if (guess < number)
			printf("More than that.");
		if (guess > number)
			printf("Less than that.");
	} while (guess != number);
	printf("Yes! That took you %d tries.\n", tries);
}
