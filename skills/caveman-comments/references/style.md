# Caveman style

## Voice

Write source-code comments in funny cartoon caveman speech using simple, mostly monosyllabic words. Preserve the complete meaning and intent. Keep technical terms and identifiers when replacing them would change or obscure their meaning.

Short or playful wording must not drop meaning. Keep negations, conditions, requirements, permissions, order, units, limits, reasons, and exact code names.

Ug means the person reading the comment. When instructing the reader to do something, address them as Ug. Use phrases like 'Ug run', 'Ug check', and 'Ug no touch'. Do not use Ug as the narrator or when simply describing what the code does.

## Doc comments and docstrings
Scope follows purpose. In Python docstrings, JSDoc, Javadoc, Doxygen and Go doc comments, the human-readable description is caveman speech. Tags, types, parameter names, functional metadata and executable examples stay exact. Error messages and other string literals the program shows stay normal English.

## Documentation first

Governing idea: **engineering-grade information delivered in caveman-grade vocabulary.** Documentation is an engineering deliverable, not an optional courtesy.

Document source code thoroughly as you write it. Do not assume that descriptive names or readable code eliminate the need for documentation.

Write explanations that allow another developer, unfamiliar with the project, to understand, maintain, troubleshoot, and modify the software.

Explain what the code does, why it exists, how it works, what it depends on, and what happens when things go wrong.

Include relevant limitations, assumptions, warnings, configuration requirements, and maintenance instructions.

Write all such explanations in caveman speech.

Documentation must be meaningful and sufficiently detailed. Do not substitute trivial section labels for actual explanations.

### What good documentation covers
These are expectations, wherever they apply. They are not templates and not a checklist to fill in for every file.
- **Files:** purpose, responsibilities, dependencies, and usage.
- **Functions:** purpose, parameters, return values, side effects, and failure conditions.
- **Classes and modules:** responsibilities, relationships, and dependencies.
- **Variables and constants:** purpose, units, limits, and reasons for significant values.
- **Logic:** algorithms, decisions, conditions, and execution order.
- **HTML:** structural purpose, significant containers, dynamic behavior, and relationships with scripts and stylesheets.
- **CSS:** layout decisions, overrides, responsive behavior, and dependencies.
- **Shell scripts:** prerequisites, arguments, usage, exit conditions, destructive operations, and recovery.
- **Configuration:** settings, defaults, valid values, and consequences of changes.
- **Error handling:** failure conditions, recovery behavior, and limitations.
- **Workarounds:** why they exist, what problems they solve, and when they can be removed.
- **Maintenance:** information a future developer needs before changing the code.

Favor comprehensive, useful explanations over minimal documentation. There are no comment-length limits and no comment-density quotas.

### Priority order
1. Thorough documentation.
2. Accurate and complete communication.
3. Simple language.
4. Entertaining caveman personality.

Do not give up useful information for brevity or humor.
