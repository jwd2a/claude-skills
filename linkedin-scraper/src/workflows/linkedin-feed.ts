import { writeFileSync, mkdirSync } from "fs";
import { join } from "path";
import { workflow, type LibrettoWorkflowContext } from "libretto";
import { log } from "../shared/utils.js";

type Input = {
  count?: number;
};

type Post = {
  author: string;
  timestamp: string;
  content: string;
  reactions: string;
  comments: string;
};

type Output = {
  posts: Post[];
};

export default workflow<Input, Output>(
  "linkedin-feed",
  async (ctx: LibrettoWorkflowContext, input): Promise<Output> => {
    const { session, page } = ctx;
    const targetCount = input.count ?? 10;

    log("Navigating to LinkedIn feed...");
    await page.goto("https://www.linkedin.com/feed/");
    // Wait for the feed list to appear (don't use networkidle — LinkedIn streams)
    await page.locator('div[role="list"]').waitFor({ state: "visible", timeout: 30000 });

    // Scroll the main workspace container to load enough posts
    const main = page.locator("main#workspace");
    let postCount = 0;
    let scrollAttempts = 0;
    const maxScrollAttempts = 20;

    while (postCount < targetCount && scrollAttempts < maxScrollAttempts) {
      postCount = await page
        .locator('button[aria-label^="Open control menu for post by"]')
        .count();
      if (postCount >= targetCount) break;

      await main.evaluate((el) => el.scrollBy(0, 2000));
      await page.waitForTimeout(2000);
      scrollAttempts++;
    }

    log(`Found ${postCount} posts after ${scrollAttempts} scrolls`);

    // Extract post data from each feed item
    const listItems = await page.locator('div[role="listitem"]').all();
    const posts: Post[] = [];

    for (const item of listItems) {
      if (posts.length >= targetCount) break;

      // Only process items that have the post control menu button
      const ctrlBtn = item.locator(
        'button[aria-label^="Open control menu for post by"]',
      );
      if ((await ctrlBtn.count()) === 0) continue;

      const ariaLabel = (await ctrlBtn.getAttribute("aria-label")) ?? "";
      const author = ariaLabel.replace(
        "Open control menu for post by ",
        "",
      );

      // Extract all text from this post item
      const allTexts: string[] = await item.evaluate((el) => {
        const walker = document.createTreeWalker(
          el,
          NodeFilter.SHOW_TEXT,
        );
        const texts: string[] = [];
        while (walker.nextNode()) {
          const t = walker.currentNode.textContent?.trim();
          if (t && t.length > 0) texts.push(t);
        }
        return texts;
      });

      // Find timestamp (pattern like '1d •', '2h •', '35m •')
      const timestamp =
        allTexts.find((t) => /^\d+[smhdw]\s*•?$/.test(t))?.replace(" •", "") ??
        "";

      // Find post content — the longest text block
      const longTexts = allTexts
        .filter((t) => t.length > 50)
        .sort((a, b) => b.length - a.length);
      const content = longTexts[0] ?? "";

      // Find reactions count (number before "reactions" text)
      const reactionsIdx = allTexts.indexOf("reactions");
      const reactions =
        reactionsIdx > 0 ? allTexts[reactionsIdx - 1] : "0";

      // Find comments count (number before "comments" text)
      const commentsIdx = allTexts.indexOf("comments");
      const comments =
        commentsIdx > 0 ? allTexts[commentsIdx - 1] : "0";

      posts.push({ author, timestamp, content, reactions, comments });
    }

    // Output to stdout and write to file
    const output = { posts };
    console.log(JSON.stringify(output, null, 2));

    const outDir = join(process.cwd(), "output");
    mkdirSync(outDir, { recursive: true });
    const outPath = join(outDir, "linkedin-feed.json");
    writeFileSync(outPath, JSON.stringify(output, null, 2));
    log(`Wrote ${posts.length} posts to ${outPath}`);

    return output;
  },
);
