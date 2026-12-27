/* WC.C - counts the lines, words and characters of text files.
   In the menu: P, then the names (WC.C HELLO.C), then R.
   Shows: the command line, reading files. */
#include <stdio.h>

main(argc, argv)
int argc;
char **argv;
{
	int i;

	if (argc < 2) {
		printf("WC file file ...  (in the menu: P for the names)\n");
		exit();
	}
	printf(" lines  words  chars\n");
	for (i = 1; i < argc; i++)
		count(argv[i]);
}

count(name)
char *name;
{
	FILE *fp;
	int c, inword;
	unsigned lines, words, chars;

	if ((fp = fopen(name, "r")) == NULL) {
		printf("%s: not there\n", name);
		return;
	}
	lines = words = chars = inword = 0;
	while ((c = getc(fp)) != EOF && c != CPMEOF) {
		chars++;
		if (c == '\n')
			lines++;
		if (isspace(c))
			inword = 0;
		else if (!inword) {
			inword = 1;
			words++;
		}
	}
	fclose(fp);
	printf("%6u %6u %6u  %s\n", lines, words, chars, name);
}
