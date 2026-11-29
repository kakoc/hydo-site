import rss from "@astrojs/rss";
import type { APIContext } from "astro";
import { publishedPosts } from "../lib/posts";

export async function GET(context: APIContext) {
  const list = await publishedPosts();
  return rss({
    title: "hydo blog",
    description: "Stories from hydo: the bugs it finds in real software, and how it finds them.",
    site: context.site ?? "https://hydo.io",
    items: list.map((post) => ({
      title: post.data.title,
      description: post.data.description,
      pubDate: post.data.date,
      link: `/blog/${post.id}/`,
    })),
    customData: "<language>en</language>",
  });
}
