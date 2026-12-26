import { useEffect, useState, type SubmitEvent } from "react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import {
  type Draft,
  getProducts,
  type Line,
  NotEnoughStock,
  type Product,
  setLine,
} from "@/lib/api"
import { guaranies } from "@/lib/format"

/** The products. Change stockVersion to read them again. */
export function Catalog({
  draft,
  stockVersion,
  onChange,
  onError,
}: {
  draft: Draft
  stockVersion: number
  onChange: (draft: Draft) => void
  onError: (error: unknown) => void
}) {
  const [search, setSearch] = useState("")
  const [products, setProducts] = useState<Product[] | null>(null)

  useEffect(() => {
    let current = true // An old answer must not replace a newer one.
    const timer = setTimeout(() => {
      getProducts(search).then(
        (found) => current && setProducts(found),
        (error) => current && onError(error)
      )
    }, 200)
    return () => {
      current = false
      clearTimeout(timer)
    }
  }, [search, stockVersion, onError])

  return (
    <section aria-labelledby="catalog">
      <h2 id="catalog" className="text-xl font-medium">
        Catálogo
      </h2>
      <Input
        type="search"
        aria-label="Buscar productos"
        placeholder="Buscar, por ejemplo: lavandina 5 litros"
        className="mt-4 h-11"
        maxLength={100}
        value={search}
        onChange={(event) => setSearch(event.target.value)}
      />
      {products?.length === 0 && (
        <p className="mt-6 text-muted-foreground">
          No encontramos “{search}”. Probá con menos palabras.
        </p>
      )}
      <ul className="mt-2">
        {products?.map((product) => (
          <ProductRow
            key={product.code}
            product={product}
            line={draft.lines.find((line) => line.code === product.code)}
            onChange={onChange}
            onError={onError}
          />
        ))}
      </ul>
    </section>
  )
}

function ProductRow({
  product,
  line,
  onChange,
  onError,
}: {
  product: Product
  line: Line | undefined
  onChange: (draft: Draft) => void
  onError: (error: unknown) => void
}) {
  const [shortage, setShortage] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setSaving(true)
    setShortage(null)
    try {
      onChange(
        await setLine(
          product.code,
          Number(form.get("quantity")),
          form.get("unit") === "unit" ? "unit" : "box"
        )
      )
    } catch (error) {
      if (error instanceof NotEnoughStock) {
        setShortage(`Solo hay ${error.available} unidades. No cambiamos nada.`)
      } else {
        onError(error)
      }
    }
    setSaving(false)
  }

  return (
    <li className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b py-4">
      <div className="min-w-56 flex-1">
        <h3 className="font-medium">{product.name}</h3>
        <p className="text-sm text-muted-foreground">
          Caja de {product.units_per_box}, {guaranies(product.box_price)}.
          Unidad, {guaranies(product.unit_price)}.
        </p>
        <p className="text-sm text-muted-foreground">
          {product.stock_units === 0
            ? "Sin stock"
            : `Hay ${product.stock_units} unidades (${product.stock_boxes} ${product.stock_boxes === 1 ? "caja completa" : "cajas completas"})`}
        </p>
        {shortage && (
          <p role="alert" className="mt-1 text-sm text-destructive">
            {shortage}
          </p>
        )}
      </div>
      {product.stock_units > 0 && (
        // The key puts the draft's quantity back when it changes somewhere else.
        <form
          key={`${line?.quantity} ${line?.unit}`}
          onSubmit={submit}
          className="flex items-center gap-2"
        >
          <Input
            name="quantity"
            type="number"
            inputMode="numeric"
            min={1}
            step={1}
            required
            defaultValue={line?.quantity ?? 1}
            aria-label={`Cantidad de ${product.name}`}
            className="h-11 w-18"
          />
          <NativeSelect
            name="unit"
            defaultValue={
              line?.unit ?? (product.stock_boxes > 0 ? "box" : "unit")
            }
            aria-label={`Cajas o unidades de ${product.name}`}
            className="[&_select]:h-11"
          >
            <NativeSelectOption value="box">cajas</NativeSelectOption>
            <NativeSelectOption value="unit">unidades</NativeSelectOption>
          </NativeSelect>
          <Button
            type="submit"
            variant={line ? "outline" : "secondary"}
            className="h-11 w-22"
            disabled={saving}
            aria-label={`${line ? "Cambiar" : "Agregar"} ${product.name}`}
          >
            {line ? "Cambiar" : "Agregar"}
          </Button>
        </form>
      )}
    </li>
  )
}
