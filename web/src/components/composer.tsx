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
          className="max-h-40 min-h-12 text-base"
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
        <InputGroupAddon align="block-end">
          <span className="text-xs font-normal text-muted-foreground">
            Las charlas se guardan 30 días y el texto se envía a Anthropic.
          </span>
          <InputGroupButton
            type="submit"
            variant="default"
            className="ml-auto size-11 aria-disabled:opacity-50"
            // Not "disabled": the group would look disabled too, and nobody would think of writing there.
            aria-disabled={!canSend}
            aria-label="Enviar"
          >
            <ArrowUp aria-hidden />
          </InputGroupButton>
        </InputGroupAddon>
      </InputGroup>
    </form>
  )
}
