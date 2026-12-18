# log-triage-agent
When a big batch of automated tests runs overnight, someone has to go through the failed runs the next morning and work out what went wrong. A lot of that time goes into recognising problems that have already happened before: the same shader timeout on the same driver, the same out-of-memory crash on the smaller GPUs. This project tries to take over that first pass.

The idea: point the tool at a folder of test logs, and it should
- pull out the errors and warnings, together with the test, build, driver and hardware they came from
- group failures that are really the same problem, even when the messages differ a bit 
- look up similar failures from the past and known issues, and use an LLM to suggest a likely root cause, showing the evidence it is based on 
- write a short Markdown report: what is new, what is already known, and which builds or drivers are affected 

I also want to expose it as an MCP tool, so an assistant like Claude Desktop can query the logs directly instead of me copying them into chat.

**Status**: work in progress 

# How it's supposed to work

1. **Parse** raw log files into structured events
2. **Group** similar error messages using sentence embeddings and clustering
3. **Retrieve** similar past failures and known issues from a ChromaDB vector store 
4. **Analyse** each failure group with an LLM agent that can call a few small tools 
(search past failures, look up a known issue, read run metadata)
5. **Report** the result as Markdown
6. **Serve** everything through an MCP server

Since real test logs from companies aren't public, I'm writing a generator that produces realistic logs with failures injected on purpose. Because I know which failure I injected into each run, I can actually measure how often the agent finds the right cause.

