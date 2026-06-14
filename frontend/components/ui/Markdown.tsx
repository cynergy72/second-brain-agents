import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** Renders markdown (GFM: tables, lists, code) styled for the dark theme.
 *  `prose` switches to a comfortable document-reading layout. */
export function Markdown({ children, prose }: { children: string; prose?: boolean }) {
  return (
    <div className={prose ? "md-body md-prose" : "md-body"}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: ({ node, ...props }) => (
            <a {...props} target="_blank" rel="noopener noreferrer" />
          ),
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
