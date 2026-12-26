import { ArrowUp } from "lucide-react"
import type { SubmitEvent } from "react"

import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupTextarea,
} from "@/components/ui/input-group"

export function Composer({
  text,
  busy,
  onText,
  onSend,
}: {
  text: string
  busy: boolean
  onText: (text: string) => void
  onSend: () => void
}) {
  const canSend = text.trim() !== "" && !busy

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (canSend) onSend()
  }

  return (
    <form onSubmit={submit}>
      <InputGroup>
        <InputGroupTextarea
          aria-label="Mensaje"
          placeholder="Escribí tu pedido"
          className="max-h-40 min-h-14"
          maxLength={1000}
          autoFocus
          value={text}
          onChange={(event) => onText(event.target.value)}
          onKeyDown={(event) => {
            // While an accent or a suggestion is being written, Enter only accepts it.
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault()
              event.currentTarget.form?.requestSubmit()
            }
          }}
        />
        <InputGroupAddon align="block-end" className="pt-1">
          <InputGroupButton
            type="submit"
            variant="default"
            size="icon-sm"
            className="ml-auto rounded-full aria-disabled:opacity-50 pointer-coarse:size-11"
            // Not "disabled": the group would look disabled too, and nobody would think of writing there.
            aria-disabled={!canSend}
            aria-label="Enviar"
          >
            <ArrowUp aria-hidden />
          </InputGroupButton>
        </InputGroupAddon>
      </InputGroup>
      <p className="mt-3 text-center text-xs text-balance text-muted-foreground">
        Las charlas se guardan 30 días y el texto se envía a Anthropic.
      </p>
    </form>
  )
}
