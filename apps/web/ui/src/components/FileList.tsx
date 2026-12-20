/* The files attached to the open thread, as a row of names above the input.
 * Owns: the markup of the list. Does not own: the list or the upload (useChat.ts attach). */
import type { ThreadFile } from "../api";

type Props = { files: ThreadFile[]; uploading: boolean };

export function FileList({ files, uploading }: Props) {
  if (files.length === 0 && !uploading) return null;
  return (
    <ul aria-label="Attached files" className="mx-auto flex w-full max-w-3xl flex-wrap gap-2 px-4 pb-2">
      {files.map((file) => (
        <li
          key={file.name}
          title={`${file.chars.toLocaleString()} characters in ${file.chunks} parts`}
          className="max-w-full truncate rounded-md border border-ctp-surface1 bg-ctp-mantle px-2 py-1 font-mono text-xs"
        >
          {file.name}
        </li>
      ))}
      {uploading && (
        <li role="status" className="px-2 py-1 text-xs text-ctp-yellow">
          Reading the file...
        </li>
      )}
    </ul>
  );
}
