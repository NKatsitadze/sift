'use client';

import { XIcon } from 'lucide-react';
import { useState } from 'react';

import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/shared/components/ui/dropdown-menu';

import { ActionButton } from './action-button';
import { HideOther } from './hide-other';
import { COMPANY_REASONS, HIDE_REASONS, type CompanyReason, type HideReason } from '../lib/types';
import { HIDE_LABEL } from '../lib/view';

interface Props {
  company: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** No reason: just hide it. */
  onHide: (reason: HideReason | null, text?: string) => void;
  onBlock: (reason: CompanyReason) => void;
}

const isAboutCompany = (reason: HideReason): reason is CompanyReason => COMPANY_REASONS.some((one) => one === reason);

export function HideMenu({ company, open, onOpenChange, onHide, onBlock }: Props) {
  const [writing, setWriting] = useState(false);
  if (writing) return <HideOther onHide={(text) => onHide('other', text)} onCancel={() => setWriting(false)} />;
  return (
    <DropdownMenu open={open} onOpenChange={onOpenChange}>
      <DropdownMenuTrigger asChild><ActionButton Icon={XIcon} label="Not for me" hint="X" /></DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-72">
        <DropdownMenuItem className="min-h-10 font-semibold lg:min-h-9" onSelect={() => onHide(null)}>Just hide it</DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuLabel>Or say what’s wrong with it</DropdownMenuLabel>
        {HIDE_REASONS.filter((reason) => !isAboutCompany(reason)).map((reason) => (
          <DropdownMenuItem key={reason} className="min-h-10 lg:min-h-9" onSelect={() => (reason === 'other' ? setWriting(true) : onHide(reason))}>
            {HIDE_LABEL[reason]}{reason === 'other' ? '...' : ''}
          </DropdownMenuItem>
        ))}
        {company ? (
          <>
            <DropdownMenuSeparator />
            <DropdownMenuLabel>Hide all jobs from <span className="break-words">{company.slice(0, 60)}</span></DropdownMenuLabel>
            {COMPANY_REASONS.map((reason) => (
              <DropdownMenuItem key={reason} className="min-h-10 lg:min-h-9" onSelect={() => onBlock(reason)}>{HIDE_LABEL[reason]}</DropdownMenuItem>
            ))}
          </>
        ) : null}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
