import { getCollection, type CollectionEntry } from "astro:content";

export type Post = CollectionEntry<"blog">;

/** The posts to show, newest first. Drafts appear only under `npm run dev`. */
export async function posts(): Promise<Post[]> {
  const all = await getCollection("blog", ({ data }) => import.meta.env.DEV || !data.draft);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

/** The posts that go into the build and the feed: never a draft. */
export async function publishedPosts(): Promise<Post[]> {
  const all = await getCollection("blog", ({ data }) => !data.draft);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

export function formatDate(d: Date): string {
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
}
