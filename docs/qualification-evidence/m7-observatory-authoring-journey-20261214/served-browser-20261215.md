# Served Studio observation — Observatory

**Runtime checkout:** verified PR #769 candidate `b32c909fbff740e963015ad5bc2d4710581e94ff`, whose tree was reconciled with canonical main after the docs-only merge `4d58d325adfc9450cbbebf9c65cd61c40226368b`. The runtime and tests match product-code baseline `72a2a3bfd99fe017f7fa29fd67ea118e77676b27`; the Studio was served from that checkout's `src/` with Python 3.14.3.

**Disposable source:** a copy of `current/project/`, Canvas `observatory-of-salt-bells`. The source `canvas.json` and the served copy had the same SHA-256 (`cf3f73ec5a0ff6984de97ee3eef62dfbe12edd75334e6b4abd299a8074ab6ce1`) before and after viewing. The original project was not opened for writes.

**Browser:** Google Chrome 159.0.8154.58, headless, via the DevTools Protocol because the computer-use browser plugin could not initialize its kernel assets in this environment. A first attempt hit existing servers on ports 8766 and 8767 and was discarded; those unrelated processes were left untouched. The valid run selected an ephemeral port, verified that its listener command line named this disposable project, and confirmed that the served Canvas list contained exactly `observatory-of-salt-bells`.

## Observed author experience

- The Studio root opened the existing canvas and displayed `Working canvas loaded · saved locally · revision 4`.
- The opening view showed the Story Vision, whole-story Architecture summary, and separate Navigation Architecture / Story Realization controls.
- Switching to Story Realization exposed the creative aim, source excerpts, and `Working revision: separate evidence and map` as working material. The screen states that working ideas and connections are not accepted story facts.
- Switching back to Narrative Architecture and then to Story Realization retained the same canvas and its saved revision. No acceptance or content-writing action was invoked.
- The Architecture review notice disclosed that scene/copy material changed after the proposal was developed, kept the proposal explicitly working/nonaccepted, and invited revision if the writing changes the story's direction.

The observed purpose is artistic: the author can move from the initial desire through working whole-story architecture to concrete literary realization while keeping Sorrel's desire, Ren's independent scholarship, and Jessa's station ambition distinct. The screen exposes the source-bound working revision in the existing canvas; it does not claim that this working prose is accepted Expression.

## Claim limit

This is an actual served-browser observation of the integrated Studio on the bounded Observatory canvas, not a human usability study. It does not join the Studio to Chapter/Book acceptance, test stale-response rejection, establish that the review notice is understandable to real authors, or qualify M6/release readiness.
