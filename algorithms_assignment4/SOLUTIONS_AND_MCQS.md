# Assignment 4 — Solutions, Explanations, and Practice MCQs

Code: `assignment4.py` (run `python3 assignment4.py`; all tests pass).

---

## 1. Work schedule (backtracking)

### 1A — How `make_schedule` works
Backtracking = **choose → explore → un-choose**.

1. `solve(i)` handles shift `i`. If `i == len(shifts)`, every shift is filled → success.
2. For each employee, `can_take(name, i)` checks the three rules:
   - **Availability**: the shift's day is in `available[name]`.
   - **Two-shift limit**: `count[name] < 2`.
   - **No overlap**: scan earlier shifts `0..i-1`; if the same person has a shift on the same day whose times intersect, reject.
3. If allowed: append the name, increment the count, recurse on `i+1`.
4. If the recursion fails, **undo** (pop the name, decrement the count) and try the next person.
5. If no one works, return `False` → the caller backtracks.

The inputs are never modified: all state lives in the local `assignment` list and `count` dict, and the function returns a copy.

**Overlap test:** `same day and a.start < b.end and b.start < a.end`.
Strict `<` is what makes Mon 9–12 and Mon 12–15 *not* overlap (12 < 12 is false).

### 1B — Tests
Result: `['Ben', 'Cleo', 'Ana', 'Ana']`

Why: Ben and Cleo only work Monday, so **Ana is the only one for Tue and Thu**. That uses both of Ana's shifts, so Ana can't take a Monday shift. The two Monday shifts overlap (9–12 and 11–14), so they need two different people → Ben and Cleo.

How backtracking finds it: it first tries Ana on Mon 9–12, which looks fine until Thursday, when Ana is already at the two-shift limit and nobody else works Thursday → dead end → undo → eventually Ben/Cleo take Monday.

No-Thursday version (`Ana: {'Mon','Tue'}`) → `None`, because nobody can cover the Thursday shift.

### 1C — Complexity
- **Complete assignments before checking rules:** each of S shifts can get any of P people → **P^S**.
- **Worst-case time:** the search tree has up to about P^S leaves (≈ P^S nodes overall). At each node, up to P candidates are tested, and the overlap check scans up to S earlier shifts → **O(S · P^S)** (exponential).
- **Why backtracking is usually faster:** it checks the rules *as soon as* a person is placed, not after all S shifts are filled. One bad choice early (e.g. giving a 3rd shift) cuts off its **whole subtree**: up to P^(S−i) completions that never get generated. In the example, everyone except Ana gets rejected straight away for Tue and Thu.

---

## 2. Climbing stairs (dynamic programming)

### 2A — Code idea
- `stairways_memo(n)`: recursion `ways(n) = ways(n-1) + ways(n-2)`, but first check the dictionary; store each result the first time it is computed.
- `stairways_table(n)`: list `ways[1..n]`, fill from the bottom up with the same formula.

### 2B — Values and base cases
| n | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| ways | 1 | 2 | 3 | 5 | 8 | 13 |

(It's the Fibonacci sequence shifted by one: ways(n) = F(n+1).)

**Why the last move comes from n−1 or n−2:** the only moves are +1 and +2, so the step you were on just before reaching n must be n−1 (last move 1) or n−2 (last move 2). There is no other option.

**Base cases:** ways(1) = 1 → `(1)`; ways(2) = 2 → `(1,1)` and `(2)`.
(Or equivalently ways(0)=1, ways(1)=1.)

### 2C — Correctness and complexity
- **Each path is counted exactly once:** split all paths to n by their **last move**.
  - Last move 1: what came before is a path to n−1 → ways(n−1) paths.
  - Last move 2: what came before is a path to n−2 → ways(n−2) paths.
  - The two groups are **disjoint** (one path can't end in both a 1 and a 2) and **cover everything** (every path ends in one of them). So the sum counts each path exactly once.
- **Time:** memo **O(n)** (each value computed once, O(1) work each; recursion depth O(n)); table **O(n)**. Space O(n) for both (the table can be reduced to O(1) by keeping only the last two values).
- **Plain recursion repeats work:** ways(n) calls ways(n−1) and ways(n−2); ways(n−1) *again* calls ways(n−2), and so on. The same subproblems are solved over and over (overlapping subproblems), so the call tree grows like Fibonacci → **O(φ^n) ≈ O(1.618^n)**, which is loosely bounded by **O(2^n)**.

---

## 3. Trie (prefixes and complete words)

### 3A — Code idea
Both functions walk down from the root one letter at a time:
- `has_prefix`: if every letter is found → `True`.
- `contains_word`: walk the same way, then also require the `'$'` key at the final node.
- Either one returns `False` **immediately** when a letter is missing.

### 3B — Tests (`['in','inn','tea','ten','to']`)
| query | has_prefix | contains_word | why |
|---|---|---|---|
| `'in'` | True | True | path exists, `'$'` at the `n` node |
| `'te'` | True | False | path exists (from tea/ten), no `'$'` |
| `'x'` | False | False | no `'x'` child of the root |

**'in' is both a word and a prefix of 'inn':** the node reached by `i → n` holds `'$'` (the word "in" ends here) **and** a child `'n'` (the path continues to "inn"). A node can have the end marker and children at the same time. That's exactly why the `'$'` marker is needed: path existence alone can't tell a word from a prefix.

```
root
├─ i ─ n ($) ─ n ($)
└─ t ─ e ─ a ($)
       │   └ n ($)
       └ o ($)
```

### 3C — Complexity
- `has_prefix`: **O(q)**. One dictionary lookup (O(1) on average) per letter.
- `contains_word`: **O(q)**. The same walk plus one more O(1) check for `'$'`.
- Neither depends on how many words are stored.
- **As soon as a letter is missing,** both functions can stop and return `False`. No longer word can exist below a missing node, so the work is O(k) where k ≤ q is the position of the first missing letter.

---

# Practice MCQs (answers at the end)

### Backtracking

**Q1.** In `make_schedule`, what does "undo the choice" mean in code?
A) Return `None` right away  
B) Remove the last name from the partial assignment and decrement that person's shift count  
C) Delete the employee from `available`  
D) Restart the search from shift 0  

**Q2.** With the given inputs, which employee must work both Tuesday and Thursday?
A) Cleo  
B) Ana  
C) No one; the schedule is impossible  
D) Ben  

**Q3.** Which shift pair overlaps?
A) Mon 9–12 and Tue 9–12  
B) Mon 9–12 and Mon 12–15  
C) Tue 9–12 and Thu 9–12  
D) Mon 9–12 and Mon 11–14  

**Q4.** Which overlap condition correctly treats Mon 9–12 and Mon 12–15 as *not* overlapping?
A) `a.end >= b.start`  
B) `a.start == b.start`  
C) `a.start <= b.end and b.start <= a.end`  
D) `a.start < b.end and b.start < a.end`  

**Q5.** For S shifts and P employees, how many complete assignments exist before any rule is checked?
A) P^S  
B) S^P  
C) P·S  
D) S!  

**Q6.** For 4 shifts and 3 employees, that number is:
A) 12  
B) 64  
C) 81  
D) 24  

**Q7.** If the overlap check scans all earlier shifts, the worst-case time of the backtracking search is best described as:
A) O(S²)  
B) O(P log S)  
C) O(P·S)  
D) O(S · P^S)  

**Q8.** Why does backtracking usually try far fewer than P^S assignments?
A) It rejects a partial assignment as soon as it breaks a rule, which skips every completion of it  
B) It only tries the first employee for each shift  
C) It uses memoization  
D) It sorts the employees first  

**Q9.** If nobody is available on Thursday, `make_schedule` returns:
A) It raises an exception  
B) An empty list  
C) `None`  
D) A partial schedule  

**Q10.** Why must Ben and Cleo (not Ana) cover the Monday shifts in the given test?
A) Ana's two-shift limit is used up by Tuesday and Thursday, which only Ana can work  
B) Ana can't work in the morning  
C) Ana is not available on Monday  
D) Ben and Cleo come first alphabetically  

### Dynamic programming

**Q11.** How many ways are there to climb 4 steps using moves of 1 or 2?
A) 4  
B) 5  
C) 6  
D) 8  

**Q12.** How many ways for n = 6?
A) 8  
B) 11  
C) 13  
D) 21  

**Q13.** Correct base cases for `stairways_table`:
A) ways(1)=1, ways(2)=2  
B) ways(1)=2, ways(2)=3  
C) ways(1)=0, ways(2)=1  
D) ways(1)=1, ways(2)=1  

**Q14.** Why does ways(n) = ways(n−1) + ways(n−2) count every path exactly once?
A) Because order does not matter  
B) Because Fibonacci numbers are always unique  
C) Paths are grouped by their final move (1 or 2); the groups don't overlap and together cover all paths  
D) Because memoization removes duplicates  

**Q15.** Time complexity of `stairways_memo(n)` and `stairways_table(n)`:
A) O(2^n) and O(n)  
B) O(n) and O(n)  
C) O(n²) and O(n)  
D) O(log n) and O(n)  

**Q16.** Plain recursion without saved results is slow because:
A) It counts some paths twice  
B) The same subproblems (e.g. ways(n−2)) are recomputed many times, so the work grows exponentially  
C) It uses too much memory for the list  
D) Python recursion is slow  

**Q17.** Which technique builds answers from the smallest subproblem upward?
A) Divide and conquer  
B) Backtracking  
C) Memoization (top-down)  
D) Tabulation (bottom-up)  

**Q18.** The extra space of `stairways_table` can be reduced to O(1) by:
A) Keeping only the last two values  
B) It cannot be reduced  
C) Using a dictionary instead of a list  
D) Using recursion  

### Tries

**Q19.** After inserting only `'tea'`, which is true?
A) `has_prefix(trie, 'te')` is True but `contains_word(trie, 'te')` is False  
B) `has_prefix(trie, 'tex')` is True  
C) `has_prefix(trie, 'tea')` is False  
D) `contains_word(trie, 'te')` is True  

**Q20.** What does the `'$'` key at a node mean?
A) The node is a leaf  
B) A stored word ends at this node  
C) The node has no children  
D) The prefix is missing  

**Q21.** With words `['in','inn','tea','ten','to']`, what is `(has_prefix('in'), contains_word('in'))`?
A) (True, False)  
B) (False, False)  
C) (False, True)  
D) (True, True)  

**Q22.** Same trie: `contains_word(trie, 'te')` returns:
A) True, because 'ten' exists  
B) True, because 'te' is on the path to 'tea'  
C) False, because the 'e' node has no '$'  
D) An error  

**Q23.** Time complexity of `has_prefix` for a query of length q (N words stored):
A) O(log N)  
B) O(N)  
C) O(q)  
D) O(q·N)  

**Q24.** When the next letter of the query is not a child of the current node, the function should:
A) Restart from the root  
B) Return False immediately  
C) Insert the missing letter  
D) Keep looking at the other branches  

**Q25.** Why can the node for "in" have both `'$'` and a child `'n'`?
A) That's a bug in `insert_word`  
B) Because tries store each word twice  
C) "in" is a complete word and also a prefix of "inn"  
D) The `'$'` marks the deepest node only  

---

## Answer key
| Q | Ans | Q | Ans | Q | Ans |
|---|---|---|---|---|---|
| 1 | B | 10 | A | 19 | A |
| 2 | B | 11 | B | 20 | B |
| 3 | D | 12 | C | 21 | D |
| 4 | D | 13 | A | 22 | C |
| 5 | A | 14 | C | 23 | C |
| 6 | C (3^4) | 15 | B | 24 | B |
| 7 | D | 16 | B | 25 | C |
| 8 | A | 17 | D |  |  |
| 9 | C | 18 | A |  |  |
