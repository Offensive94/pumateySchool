/**
 * Table components.
 */

import { HTMLAttributes, forwardRef } from 'react'
import { cn } from '@/utils'

interface TableProps extends HTMLAttributes<HTMLTableElement> {}

export const Table = forwardRef<HTMLTableElement, TableProps>(
  ({ className, children, ...props }, ref) => (
    <div className="overflow-x-auto">
      <table ref={ref} className={cn('w-full text-sm text-left', className)} {...props}>
        {children}
      </table>
    </div>
  )
)

Table.displayName = 'Table'

export const TableHeader = forwardRef<HTMLTableSectionElement, HTMLAttributes<HTMLTableSectionElement>>(
  ({ className, children, ...props }, ref) => (
    <thead ref={ref} className={cn('[&_tr]:border-b', className)} {...props}>
      {children}
    </thead>
  )
)

TableHeader.displayName = 'TableHeader'

export const TableBody = forwardRef<HTMLTableSectionElement, HTMLAttributes<HTMLTableSectionElement>>(
  ({ className, children, ...props }, ref) => (
    <tbody ref={ref} className={cn('[&_tr:last-child]:border-0', className)} {...props}>
      {children}
    </tbody>
  )
)

TableBody.displayName = 'TableBody'

export const TableRow = forwardRef<HTMLTableRowElement, HTMLAttributes<HTMLTableRowElement>>(
  ({ className, children, ...props }, ref) => (
    <tr ref={ref} className={cn('border-b border-secondary-100 hover:bg-secondary-50 transition-colors', className)} {...props}>
      {children}
    </tr>
  )
)

TableRow.displayName = 'TableRow'

export const TableHead = forwardRef<HTMLTableCellElement, HTMLAttributes<HTMLTableCellElement>>(
  ({ className, children, ...props }, ref) => (
    <th
      ref={ref}
      className={cn('px-4 py-3 font-medium text-secondary-500 uppercase tracking-wider bg-secondary-50 border-b border-secondary-200', className)}
      {...props}
    >
      {children}
    </th>
  )
)

TableHead.displayName = 'TableHead'

export const TableCell = forwardRef<HTMLTableCellElement, HTMLAttributes<HTMLTableCellElement>>(
  ({ className, children, ...props }, ref) => (
    <td ref={ref} className={cn('px-4 py-3 border-b border-secondary-100', className)} {...props}>
      {children}
    </td>
  )
)

TableCell.displayName = 'TableCell'

export const TableCaption = forwardRef<HTMLTableCaptionElement, HTMLAttributes<HTMLTableCaptionElement>>(
  ({ className, children, ...props }, ref) => (
    <caption ref={ref} className={cn('px-4 py-3 text-sm text-secondary-500', className)} {...props}>
      {children}
    </caption>
  )
)

TableCaption.displayName = 'TableCaption'

// Helper to create a complete table
export interface Column<T> {
  header: string
  accessor: keyof T | ((item: T) => React.ReactNode)
  cell?: (item: T) => React.ReactNode
  className?: string
  headerClassName?: string
}

export function DataTable<T>({
  data,
  columns,
  keyAccessor = 'id' as keyof T,
  className,
  emptyMessage = 'Нет данных',
  rowClassName,
}: {
  data: T[]
  columns: Column<T>[]
  keyAccessor?: keyof T
  className?: string
  emptyMessage?: string
  rowClassName?: string | ((item: T) => string)
}) {
  return (
    <Table className={className}>
      <TableHeader>
        <TableRow>
          {columns.map((column, index) => (
            <TableHead key={index} className={column.headerClassName}>
              {column.header}
            </TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.length === 0 ? (
          <TableRow>
            <TableCell colSpan={columns.length} className="text-center py-8 text-secondary-500">
              {emptyMessage}
            </TableCell>
          </TableRow>
        ) : (
          data.map((item, rowIndex) => (
            <TableRow key={String(item[keyAccessor])} className={typeof rowClassName === 'function' ? rowClassName(item) : rowClassName}>
              {columns.map((column, colIndex) => (
                <TableCell key={colIndex} className={column.className}>
                  {column.cell ? column.cell(item) : String(item[column.accessor as keyof T] ?? '')}
                </TableCell>
              ))}
            </TableRow>
          ))
        )}
      </TableBody>
    </Table>
  )
}