/**
 * Avatar component.
 */

import { ImageHTMLAttributes, forwardRef } from 'react'
import { cn } from '@/utils'
import { getInitials } from '@/utils'

interface AvatarProps extends ImageHTMLAttributes<HTMLImageElement> {
  src?: string | null
  alt?: string
  name?: string
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl'
  shape?: 'circle' | 'square'
  fallback?: React.ReactNode
}

export const Avatar = forwardRef<HTMLImageElement, AvatarProps>(
  ({ src, alt, name, size = 'md', shape = 'circle', fallback, className, ...props }, ref) => {
    const sizes = {
      xs: 'h-6 w-6 text-xs',
      sm: 'h-8 w-8 text-sm',
      md: 'h-10 w-10 text-base',
      lg: 'h-12 w-12 text-lg',
      xl: 'h-16 w-16 text-xl',
    }

    const shapes = {
      circle: 'rounded-full',
      square: 'rounded-lg',
    }

    const [imageError, setImageError] = useState(false)

    const showFallback = !src || imageError

    if (showFallback && fallback) {
      return (
        <div
          ref={ref}
          className={cn(
            'inline-flex items-center justify-center bg-primary-100 text-primary-700 font-medium',
            sizes[size],
            shapes[shape],
            className
          )}
          {...props}
        >
          {fallback}
        </div>
      )
    }

    if (showFallback && name) {
      const [firstName, lastName] = name.split(' ')
      return (
        <div
          ref={ref}
          className={cn(
            'inline-flex items-center justify-center bg-primary-100 text-primary-700 font-medium',
            sizes[size],
            shapes[shape],
            className
          )}
          {...props}
        >
          {getInitials(firstName || '', lastName || '')}
        </div>
      )
    }

    return (
      <img
        ref={ref}
        src={src}
        alt={alt || name || 'Avatar'}
        className={cn('object-cover', sizes[size], shapes[shape], className)}
        onError={() => setImageError(true)}
        {...props}
      />
    )
  }
)

Avatar.displayName = 'Avatar'

import { useState } from 'react'

/**
 * Avatar group for stacked avatars
 */
interface AvatarGroupProps {
  avatars: Array<{ src?: string; name?: string; id: string }>
  max?: number
  size?: AvatarProps['size']
  className?: string
}

export const AvatarGroup = ({ avatars, max = 5, size = 'md', className }: AvatarGroupProps) => {
  const visibleAvatars = avatars.slice(0, max)
  const remainingCount = avatars.length - max

  const sizes = {
    xs: '-space-x-1',
    sm: '-space-x-1.5',
    md: '-space-x-2',
    lg: '-space_x-2.5',
    xl: '-space_x-3',
  }

  return (
    <div className={cn('flex items-center', sizes[size], className)}>
      {visibleAvatars.map((avatar, index) => (
        <Avatar
          key={avatar.id}
          src={avatar.src}
          name={avatar.name}
          size={size}
          className={cn('border-2 border-white ring-1 ring-secondary-200', index === 0 ? '' : '-ml-2')}
        />
      ))}
      {remainingCount > 0 && (
        <div
          className={cn(
            'inline-flex items-center justify-center bg-secondary-100 text-secondary-600 font-medium border-2 border-white ring-1 ring-secondary-200',
            sizes[size],
            'rounded-full'
          )}
        >
          +{remainingCount}
        </div>
      )}
    </div>
  )
}