static unsigned long long _atv_raw_dummy_slot;
#define FN(name, type) ((type)(void *)0)
#define VAR(name, type) (*((type *)(void *)&_atv_raw_dummy_slot))

/* raw multiboot bin delivered intact; skip ELF image copy and offset patches */
/* skip PAYLOAD_kernel_main call for raw multiboot bin */
