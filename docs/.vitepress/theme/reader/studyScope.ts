import { BOOKS } from './books.ts'

// Use the page's source path so directory URLs and index.html share a scope.
// A course index, appendix or lab can belong to a book without being a lesson.
export function studyScope(relativePath: string) {
  const path = '/' + relativePath.replace(/^\//, '').replace(/\.(md|html)$/, '')
  const course = BOOKS.find(([prefix]) => path.startsWith(prefix))
  const slug = path.slice(1).replace('/notebooks/', '/')
  return {
    slug,
    name: course?.[1],
    home: path === '/index' || path === '/',
    // Aliases (e.g. Datawhale notebooks) use the book name. A collection
    // (e.g. post-training) includes all registered books below its directory.
    includes: (e: { slug: string; book: string }) =>
      !course || e.book === course[1] || ('/' + e.slug).startsWith(course[0]),
  }
}
