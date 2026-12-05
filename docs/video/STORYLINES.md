# Storylines

**A. Over-the-shoulder (picked).** One continuous screen recording of a developer using the factory on a real desktop.
They run `python pg/run.py --llm mock`, watch look-alike ideas get blocked, then follow one task (`conflicts_with`) through
its instruction, hidden tests, patch, Docker validation, Harbor, the prover, the report and the deck.
Beats: hook (who checks the tasks?) → the gap → run → novelty → one task → proof → Harbor → prover → five tasks → numbers → rerun → end.

**B. The skeptic's audit.** Opens on a judge's question, "how do I know these tasks aren't junk?". The recording attacks one
task (empty patch, half solution, saboteur, 27 mutants); every attack is caught. Only then does it pull back to the factory.

**C. Split screen to one.** Terminal, editor, Docker logs and Harbor play at once as parallel gates, then collapse into the
single result that matters: reward 1.0.
