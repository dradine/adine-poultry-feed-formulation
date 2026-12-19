create index if not exists inventory_reservations_tenant_lot_fk_idx
  on public.inventory_reservations (tenant_id, lot_id);

create index if not exists inventory_reservations_tenant_consumed_movement_fk_idx
  on public.inventory_reservations (tenant_id, consumed_movement_id);
