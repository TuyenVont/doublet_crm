<template>
  <div
    class="my-1.5 flex w-[320px] max-w-[calc(100vw-2rem)] flex-col gap-2.5 rounded-xl border border-outline-gray-2 bg-surface-white p-3 shadow-xl focus:outline-none"
    @click.stop
  >
    <div class="flex items-center justify-between gap-2">
      <div class="text-sm font-semibold text-ink-gray-9">
        {{ __('Assign To') }}
      </div>
      <button
        v-if="assignees.length"
        type="button"
        class="text-xs font-medium text-ink-gray-5 hover:text-ink-gray-9"
        @click="clearAllAssignees"
      >
        {{ __('Clear Selection') }}
      </button>
    </div>

    <!-- Selected assignees chips -->
    <div
      v-if="assignees.length"
      class="flex flex-wrap items-center gap-1.5"
    >
      <div
        v-for="assignee in assignees"
        :key="assignee.name"
        class="inline-flex max-w-full items-center gap-1 rounded-full border border-outline-gray-2 bg-surface-gray-1 py-0.5 pl-0.5 pr-1.5 text-xs text-ink-gray-8"
        :title="assignee.name"
      >
        <UserAvatar :user="assignee.name" size="xs" />
        <span class="truncate">{{ getUser(assignee.name).full_name || assignee.name }}</span>
        <button
          type="button"
          class="inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-ink-gray-5 hover:bg-surface-gray-3 hover:text-ink-gray-9"
          :aria-label="__('Remove')"
          @click.stop="removeValue(assignee.name)"
        >
          <span class="lucide-x h-3 w-3" aria-hidden="true" />
        </button>
      </div>
    </div>

    <!-- Single-layer inline search (no nested Popover) -->
    <div class="relative">
      <input
        v-model="userSearchQuery"
        type="search"
        class="h-9 w-full rounded-lg border border-outline-gray-2 bg-surface-white px-3 text-sm text-ink-gray-9 placeholder:text-ink-gray-4 focus:border-[var(--dt-royal)] focus:outline-none focus:ring-2 focus:ring-[var(--dt-royal)]/20"
        :placeholder="__('Search')"
      />
    </div>

    <!-- Inline scrollable user list -->
    <ul class="max-h-52 space-y-0.5 overflow-y-auto overflow-x-hidden pr-0.5">
      <li
        v-for="userName in filteredEligibleUsers"
        :key="userName"
      >
        <button
          type="button"
          class="flex w-full min-w-0 items-center gap-2 rounded-lg px-2 py-1.5 text-left text-sm transition-colors hover:bg-surface-gray-2"
          :class="isAssigned(userName) ? 'bg-surface-gray-1 font-medium text-[var(--dt-navy)]' : 'text-ink-gray-8'"
          @click.stop="toggleAssignee(userName)"
        >
          <UserAvatar :user="userName" size="sm" class="shrink-0" />
          <span class="min-w-0 flex-1 truncate" :title="userName">
            {{ getUser(userName).full_name || userName }}
          </span>
          <span
            v-if="isAssigned(userName)"
            class="lucide-check h-4 w-4 shrink-0 text-[var(--dt-royal)]"
            aria-hidden="true"
          />
        </button>
      </li>
      <li
        v-if="!filteredEligibleUsers.length"
        class="px-2 py-3 text-center text-xs text-ink-gray-5"
      >
        {{ __('No results found') }}
      </li>
    </ul>

    <div class="flex items-center justify-between gap-2 border-t border-outline-gray-2 pt-2">
      <div
        class="cursor-pointer select-none text-sm text-ink-gray-7"
        @click="assignToMe = !assignToMe"
      >
        {{ __('Assign To Me') }}
      </div>
      <Switch v-model="assignToMe" @click.stop />
    </div>
  </div>
</template>

<script setup>
import UserAvatar from '@/components/UserAvatar.vue'
import Link from '@/components/Controls/Link.vue'

import {
  usersStore,
} from '@/stores/users'

import {
  Tooltip,
  Switch,
  createResource,
} from 'frappe-ui'

import {
  useTelemetry,
} from 'frappe-ui/frappe'

import {
  computed,
  ref,
  watch,
} from 'vue'

const props = defineProps({
  doctype: {
    type: String,
    default: '',
  },

  docname: {
    type: String,
    default: '',
  },

  open: {
    type: Boolean,
    default: false,
  },

  onUpdate: {
    type: Function,
    default: null,
  },
})

const {
  capture,
} = useTelemetry()

const assignees = defineModel({
  type: Array,
  default: () => [],
})

const oldAssignees = ref([])
const assignToMe = ref(false)

const error = ref('')

const {
  users,
  getUser,
} = usersStore()

/*
 * CRM users được ưu tiên.
 *
 * Nếu crmUsers đang rỗng hoặc chưa được cấu hình,
 * fallback sang allUsers để Assign To không bị
 * "No results found".
 */
const eligibleUserNames =
  computed(() => {
    const crmUsers =
      users.data?.crmUsers ||
      []

    const allUsers =
      users.data?.allUsers ||
      []

    const source =
      crmUsers.length
        ? crmUsers
        : allUsers

    return source
      .map(
        (user) =>
          user.name
      )
      .filter(
        (name) =>
          name &&
          name !== 'Guest'
      )
  })

const userSearchQuery = ref('')

const filteredEligibleUsers = computed(() => {
  const q = userSearchQuery.value.trim().toLowerCase()
  const list = eligibleUserNames.value || []
  if (!q) return list
  return list.filter((name) => {
    const full = (getUser(name)?.full_name || '').toLowerCase()
    return name.toLowerCase().includes(q) || full.includes(q)
  })
})

function isAssigned(name) {
  return assignees.value.some((a) => a.name === name)
}

function toggleAssignee(name) {
  if (isAssigned(name)) removeValue(name)
  else addValue(name)
}

function clearAllAssignees() {
  assignToMe.value = false
  assignees.value = []
}

const removeValue = (
  value
) => {
  if (
    value ===
    getUser('').name
  ) {
    assignToMe.value =
      false
  }

  assignees.value =
    assignees.value.filter(
      (assignee) =>
        assignee.name !==
        value
    )
}

const addValue = (
  value
) => {
  if (!value) {
    return false
  }

  if (
    value ===
    getUser('').name
  ) {
    assignToMe.value =
      true
  }

  error.value = ''

  const obj = {
    name: value,

    image:
      getUser(value)
        .user_image,

    label:
      getUser(value)
        .full_name,
  }

  if (
    !assignees.value.find(
      (assignee) =>
        assignee.name ===
        value
    )
  ) {
    assignees.value.push(
      obj
    )
  }

  return true
}

watch(
  assignToMe,
  (val) => {
    const user =
      getUser('')

    if (val) {
      addValue(
        user.name
      )
    } else {
      removeValue(
        user.name
      )
    }
  }
)

watch(
  () => props.open,

  (val) => {
    if (val) {
      oldAssignees.value = [
        ...(
          assignees.value ||
          []
        ),
      ]

      assignToMe.value =
        assignees.value.some(
          (assignee) =>
            assignee.name ===
            getUser('').name
        )
    } else {
      updateAssignees()
    }
  },

  {
    immediate: true,
  }
)

async function updateAssignees() {
  if (
    JSON.stringify(
      oldAssignees.value
    ) ===
    JSON.stringify(
      assignees.value
    )
  ) {
    return
  }

  const removedAssignees =
    oldAssignees.value
      .filter(
        (assignee) =>
          !assignees.value.find(
            (a) =>
              a.name ===
              assignee.name
          )
      )
      .map(
        (assignee) =>
          assignee.name
      )

  const addedAssignees =
    assignees.value
      .filter(
        (assignee) =>
          !oldAssignees.value.find(
            (a) =>
              a.name ===
              assignee.name
          )
      )
      .map(
        (assignee) =>
          assignee.name
      )

  if (props.onUpdate) {
    props.onUpdate(
      addedAssignees,
      removedAssignees,
      addAssignees,
      removeAssignees
    )

    return
  }

  if (
    removedAssignees.length
  ) {
    await removeAssignees.submit(
      removedAssignees
    )
  }

  if (
    addedAssignees.length
  ) {
    await addAssignees.submit(
      addedAssignees
    )
  }
}

const addAssignees =
  createResource({
    url:
      'frappe.desk.form.assign_to.add',

    makeParams:
      (
        addedAssignees
      ) => ({
        doctype:
          props.doctype,

        name:
          props.docname,

        assign_to:
          addedAssignees,
      }),

    onSuccess: () => {
      capture(
        'assign_to',
        {
          doctype:
            props.doctype,
        }
      )
    },
  })

const removeAssignees =
  createResource({
    url:
      'doublet_crm.api.remove_assignments',

    makeParams:
      (
        removedAssignees
      ) => ({
        doctype:
          props.doctype,

        name:
          props.docname,

        assignees:
          removedAssignees,
      }),
  })
</script>
