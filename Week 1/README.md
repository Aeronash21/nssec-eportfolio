# Week 1 – Python Foundations and Data Analysis

## 1. Aim
The lab builds the Python foundations the rest of the module depends on: data types, conditions, loops, functions, user input and basic data analysis with pandas. The last three exercises (a password strength checker, a Caesar cipher and Hangman) are small security-flavoured programs, which let me link the basics to ideas from the lecture such as confidentiality, brute-force attacks, and validating input.

## 2. Key concepts
- CIA triad: confidentiality (only authorised people can read data), integrity (data isn't changed without authorisation) and availability (systems work when needed). The Caesar cipher is a confidentiality mechanism. The password checker supports authentication, which protects all three.
- Passive and active attacks (X.800): someone who intercepts a Caesar-encrypted message and reads it is carrying out a passive attack (release of message contents). Changing the ciphertext in transit would be an active attack (modification of messages), and Caesar can't detect it.
- Open design: a mechanism shouldn't rely on attackers not knowing how it works. Caesar's algorithm being public isn't the problem. Its key space is: there are only 25 useful keys.
- Attack surface: every input() is code that handles untrusted data, so validating it (Hangman only accepts a single new letter) shrinks what an attacker or a careless user can break.
- Data analysis: pandas checks such as isnull() and duplicated() are simple integrity checks on a dataset before you trust any results from it.

## 3. What I did
# Task 1 – In-class notebook (lab sheet exercise 1)
- Worked through the module notebook and answered every "please solve" cell: big-number arithmetic, VAT variables, doubling user input, appending input to a list, pass/fail conditions and looping over a list.
- Code: introToPython.ipynb
- What the result shows: Python integers have no size limit (two 44-digit numbers multiply exactly), and input() always returns a string, so it has to be converted before doing maths with it.
# Task 2 – Revision maths and data types (revision and exercise 2)
- One cell for the six operators (+ - * / % **) with labelled output. A list, tuple, dictionary (language → release year), set and string, with type() printed for each.
- Code: week1Exercises.ipynb, revision and exercise 2 cells
- What the result shows: the set prints in a different order from the one I typed, because sets are unordered. / always returns a float (17 / 5 = 3.4).
# Task 3 – Conditions and loops (exercises 3 and 4)
- Sign check with if/elif/else. A vowel/consonant check that also handles empty input or input that doesn't start with a letter. An equality check that converts both inputs to float, so 3 and 3.0 count as equal. range() loops, plus a while loop for Fibonacci.
- Code: week1Exercises.ipynb, exercises 3 and 4
# Task 4 – Functions (exercise 5)
- addNumbers, findLargest (written by hand instead of with max(), so the logic is visible, and returning None for an empty list) and countVowels.
- Code: week1Exercises.ipynb, exercise 5
# Task 5 – Password strength checker (exercise 6)
- checkPassword() loops over the password once and sets flags for uppercase, lowercase and special characters (string.punctuation). It then collects every rule the password fails, so the message lists all of the problems, not just the first.
- Used getpass for the interactive version, so the password isn't shown on screen or saved in the notebook output that gets pushed to GitHub.
- Code: week1Exercises.ipynb, exercise 6
# Task 6 – Caesar cipher (exercise 7)
- caesarCipher(message, key, mode) uses ord(), chr() and % 26 to wrap around the alphabet. Decrypting is the same as encrypting with -key. Upper and lower case are kept, and spaces and punctuation pass through unchanged.
- Code: week1Exercises.ipynb, exercise 7
# Task 7 – Hangman (exercise 8)
- playHangman(wordList, maxGuesses) picks a word with random.choice, builds the _ _ _ display with a loop, and only counts a wrong guess when the input is a single new letter. Invalid input and repeated guesses are rejected without costing a life.
- Code: week1Exercises.ipynb, exercise 8
# Task 8 – Data analysis
- Ran the provided pandas walkthrough on the UCI Student Performance dataset (395 students, 33 columns). Then I added a pass rate on G3 and the average G3 by weekly study time, with a bar chart.
- Code: Intro_to_Python.ipynb, last two cells
- What the result shows: 67.1% of students passed (G3 ≥ 10). Students who studied more than 5 hours a week averaged about 11.3–11.4, compared with about 10.1 for those who studied less than that. That gap of roughly 1.3 points out of 20 is small next to the overall spread of grades (standard deviation 4.6). The pattern isn't steady either: bands 1 and 2 are almost identical (10.05 and 10.17), and band 4 is slightly lower than band 3 (11.26 and 11.40), although band 4 has only 27 students. This is not proof that more study causes higher grades: study time is self-reported in rough bands, half the students are in one band (198 of 395), and 38 students (9.6%) have a final grade of 0, which pulls the averages down. Earlier grades (G1, G2) are a much stronger predictor of the final grade, as the heatmap shows.

## 4. Problems and debugging
- The lab sheet's password example doesn't match its own rule. The sheet says "password" should fail the length rule, but it is exactly 8 characters, so it passes "at least 8". I followed the rule as written (len(password) < 8 fails) and noted the mismatch instead of changing the code to match the example.
- The Hangman sample output doesn't match the word "python". It shows o in 4th position (it's 5th), and guessing t and p reveals nothing even though both are in the word. I built the game from the rules, and my output shows _ _ _ _ o _ after guessing o.
- There was a gap in the pass/fail logic. The notebook passes mark > 5, and the exercise fails mark < 5, so a mark of exactly 5 printed nothing. I fixed it with else in the user-input version.
- isupper() isn't the same as "A–Z". 'É'.isupper() is True, and the ord() maths would turn it into a random letter. I switched to 'A' <= ch <= 'Z', so accented letters pass through unchanged (Café Éclair → Fdié Éfodlu).
- findLargest([]) crashed with IndexError because of numList[0]. I added a guard that returns None.
- Non-numeric input crashes the scripts. float(input()) raises ValueError on input like abc or an empty string. I've left this as a known limitation (see section 6).
- pip install pandas in a notebook cell only works through IPython's automagic. %pip install pandas reliably installs into the running kernel. I used requirements.txt instead.

## 5. Going further
- Checking the password checker against current guidance. NIST SP 800-63B-4 (2025) now says verifiers must not impose composition rules like "one uppercase, one special character". It asks for length (at least 15 characters when a password is the only factor) and for screening against lists of common or breached passwords. I added checkPasswordNist() with a small blocklist. It shows that the sheet's "strong" example Pa$$word123 passes the lab rules but is a well-known weak password, while purple tractor eats biscuits fails the lab rules but is far harder to guess.
- Breaking the Caesar cipher. bruteForce() prints all 25 possible decryptions of an intercepted message. crackCaesar() picks the right key automatically by counting common English words, so no human has to read the list. It recovered key 11 straight away.
- Hiding passwords. I used getpass so a real password never appears in the notebook output pushed to GitHub.
- More analysis of the dataset. I added the G3 pass rate and a chart of study time against final grade.

## 6. Security analysis
# Password checker
- Strengths: it explains every rule a password fails, and getpass protects confidentiality on screen and in the repo.
- Limitations: composition rules push users towards predictable patterns (Pa$$word123), and the checker doesn't know about breached passwords, so an attacker using a dictionary or credential-stuffing list would still get in. It also doesn't store anything. Storing passwords safely (salted, slow hashing) is Week 3.
# Caesar cipher
- Confidentiality: it only offers confidentiality, and only in theory. With 25 keys, an eavesdropper (a passive attack) can brute-force it instantly, as crackCaesar() shows.
- Integrity and authentication: it provides neither. An active attacker can change the ciphertext and the receiver can't tell. This is why Week 2 moves to AES, which has a 128-bit or larger key space, combined with RSA for key exchange.
# Hangman and input handling
- Validated input (one new letter) is a fail-safe default: anything unexpected is rejected, not processed.
- The number exercises don't validate input, so a bad value crashes them. That's a small availability problem, and in a networked program it's the kind of bug that becomes a denial of service.
- random is predictable by design. Anything security-related (tokens, keys, temporary passwords) should use the secrets module.
# The dataset
- The lecture uses student grades as its example of a high-confidentiality asset, and "change a final grade" as its attack-tree example (integrity).
- The dataset I analysed is public and anonymised, which lowers the confidentiality impact. The isnull() and duplicated() checks are basic integrity checks before trusting the results.

## 7. Reflection
This week was mainly about getting comfortable with Python before the module moves on to networking. Most of the basics were familiar to me. What stood out most was how the small security exercises connected to the lecture. The password checker rated Pa$$word123 as strong under the lab's rules, but it is a well-known weak password, and NIST's current guidance has moved away from composition rules entirely. That showed me that code can be correct against its specification and still insecure if the specification itself is weak. Breaking the Caesar cipher with a short brute-force script made the idea of key space much clearer than the slides did, and it explains why Week 2 moves to AES.

I also noticed that two of the lab sheet's examples didn't match its own rules, which reminded me to test against the requirements, not the sample output.

If I did this lab again, I would add input validation with try/except instead of letting bad input crash the scripts.

## References
- Cortez, P. and Silva, A. (2008) 'Using data mining to predict secondary school student performance', Proceedings of the 5th Future Business Technology Conference. Dataset: UCI Machine Learning Repository, Student Performance.
- ITU-T (1991) X.800: Security architecture for Open Systems Interconnection for CCITT applications.
- NIST (2025) SP 800-63B-4: Digital Identity Guidelines – Authentication and Authenticator Management. Available at: https://pages.nist.gov/800-63-4/sp800-63b.html
- NIST (2004) FIPS 199: Standards for Security Categorization of Federal Information and Information Systems.
- Python Software Foundation (n.d.) Python documentation: string, getpass, random and secrets modules. Available at: https://docs.python.org/3/
- Stallings, W. Network Security Essentials. Prentice Hall (module reading list).