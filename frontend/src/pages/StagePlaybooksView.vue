<template>
  <div class="flex h-full flex-col overflow-hidden bg-gray-50/70">
    <LayoutHeader>
      <template #left-header>
        <div class="flex items-center gap-2">
          <Button
            variant="ghost"
            icon="chevron-left"
            :aria-label="__('Back to Deals')"
            @click="router.push({ name: 'Deals' })"
          />
          <div class="flex min-w-0 items-center gap-1 text-lg-medium text-ink-gray-9">
            <button
              type="button"
              class="shrink-0 text-ink-gray-6 hover:text-ink-gray-9"
              @click="router.push({ name: 'Deals' })"
            >
              {{ __('Deals') }}
            </button>
            <span class="text-ink-gray-4">/</span>
            <span class="truncate">{{ __('Stage Playbooks') }}</span>
          </div>
        </div>
      </template>

      <template #right-header>
        <div class="flex items-center gap-2">
          <Button
            variant="subtle"
            icon="refresh-cw"
            :loading="loading"
            @click="loadPlaybooks"
          />
          <Button
            v-if="canManage && selectedStage"
            variant="solid"
            :loading="saving"
            :disabled="saving"
            @click="saveSelectedPlaybook"
          >
            {{ __('Save Playbook') }}
          </Button>
        </div>
      </template>
    </LayoutHeader>

    <div class="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
      <div class="mx-auto max-w-5xl space-y-6">
        <!-- LOADING -->
        <div v-if="loading && !stages.length" class="space-y-4">
          <div class="h-24 animate-pulse rounded-xl bg-surface-gray-2" />
          <div class="h-64 animate-pulse rounded-xl bg-surface-gray-2" />
        </div>

        <!-- LOAD ERROR -->
        <div
          v-else-if="loadError"
          role="alert"
          class="space-y-3 rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700"
        >
          <p>{{ loadError }}</p>
          <Button v-if="!isPermissionError" variant="subtle" size="sm" @click="loadPlaybooks">
            {{ __('Retry') }}
          </Button>
        </div>

        <template v-else>
          <!-- READ-ONLY BANNER FOR NON-MANAGERS -->
          <div
            v-if="!canManage"
            class="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
          >
            {{ __('Only Sales Manager or System Manager can edit Stage Playbooks. You are viewing in read-only mode.') }}
          </div>

          <!-- PIPELINE SELECTOR & MANAGEMENT (EXT-18) -->
          <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-outline-gray-2 bg-white px-4 py-3">
            <div class="flex flex-wrap items-center gap-2">
              <span class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5">
                {{ __('Pipeline') }}
              </span>
              <select
                v-model="selectedPipelineName"
                class="dt-filter-select h-9 min-w-[220px] rounded-lg border border-outline-gray-2 bg-white text-sm font-medium text-ink-gray-9"
                @change="onPipelineSelect"
              >
                <option v-for="pl in pipelines" :key="pl.name" :value="pl.name">
                  {{ pl.pipeline_name }}{{ pl.is_default ? ` (${__('Default')})` : '' }}{{ !pl.enabled ? ` (${__('Disabled')})` : '' }}
                </option>
              </select>
            </div>
            <div v-if="canManage" class="flex flex-wrap items-center gap-2">
              <Button variant="subtle" size="sm" iconLeft="edit-2" :disabled="!selectedPipelineObj" @click="openPipelineModal(selectedPipelineObj)">
                {{ __('Edit Pipeline') }}
              </Button>
              <Button variant="subtle" size="sm" iconLeft="plus" @click="openPipelineModal(null)">
                {{ __('New Pipeline') }}
              </Button>
            </div>
          </div>

          <!-- MAIN EDITOR GRID -->
          <div class="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <!-- STAGES LIST -->
            <div class="rounded-xl border border-outline-gray-2 bg-white p-4 lg:col-span-4">
              <div class="mb-3 flex items-center justify-between gap-2">
                <h2 class="text-sm font-semibold text-ink-gray-9">
                  {{ __('Deal Stages') }}
                </h2>
                <Button
                  v-if="canManage && selectedPipelineName"
                  variant="subtle"
                  size="sm"
                  iconLeft="plus"
                  @click="openStageModal(null)"
                >
                  {{ __('Add Stage') }}
                </Button>
              </div>
              <div class="space-y-1.5">
                <button
                  v-for="stage in filteredStages"
                  :key="stage.name"
                  type="button"
                  class="flex w-full items-center justify-between gap-2 rounded-lg border px-3 py-2 text-left text-sm transition-colors"
                  :class="
                    selectedStageName === stage.name
                      ? 'border-gray-900 bg-gray-900 text-white'
                      : 'border-outline-gray-1 bg-white text-ink-gray-8 hover:bg-surface-gray-1'
                  "
                  @click="selectStage(stage.name)"
                >
                  <div class="min-w-0 flex-1">
                    <div class="truncate font-medium">
                      {{ __(stage.stage_name || stage.name) }}
                    </div>
                    <div
                      class="text-[11px]"
                      :class="selectedStageName === stage.name ? 'text-gray-300' : 'text-ink-gray-5'"
                    >
                      {{ __(stage.stage_type) }}
                    </div>
                  </div>
                  <span
                    class="shrink-0 rounded-full px-2 py-0.5 text-[11px] font-medium tabular-nums"
                    :class="
                      selectedStageName === stage.name
                        ? 'bg-white/20 text-white'
                        : 'bg-surface-gray-2 text-ink-gray-7'
                    "
                  >
                    {{ stage.steps.length }}
                  </span>
                </button>
              </div>
            </div>

            <!-- PLAYBOOK EDITOR -->
            <div class="rounded-xl border border-outline-gray-2 bg-white p-5 lg:col-span-8">
              <div v-if="!selectedStage" class="text-sm text-ink-gray-5">
                {{ __('Select a Deal Stage to view or configure its playbook.') }}
              </div>

              <div v-else class="space-y-5">
                <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-1 pb-3">
                  <div>
                    <h2 class="text-base font-semibold text-ink-gray-9">
                      {{ __(selectedStage.stage_name || selectedStage.name) }}
                    </h2>
                    <p class="text-xs text-ink-gray-5">
                      {{ __('Configure guidance steps and automatic Task rules when a Deal enters this stage.') }}
                    </p>
                  </div>
                  <Button
                    v-if="canManage"
                    variant="subtle"
                    iconLeft="plus"
                    @click="addStep"
                  >
                    {{ __('Add Step') }}
                  </Button>
                </div>

                <!-- REQUIRED FIELDS TO ENTER STAGE (EXT-16) -->
                <div class="space-y-3 rounded-xl border border-outline-gray-2 bg-gray-50/70 p-4">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 class="text-sm font-semibold text-ink-gray-9">
                        {{ __('Required Fields to Enter Stage') }}
                      </h3>
                      <p class="text-xs text-ink-gray-5">
                        {{ __('Deals must satisfy these enabled fields before entering this stage.') }}
                      </p>
                    </div>
                    <div v-if="canManage" class="flex items-center gap-2">
                      <Button variant="subtle" size="sm" iconLeft="plus" @click="addRequiredField">
                        {{ __('Add Field') }}
                      </Button>
                      <Button
                        variant="solid"
                        size="sm"
                        :loading="savingRules"
                        :disabled="savingRules"
                        @click="saveSelectedRequiredFields"
                      >
                        {{ __('Save Rules') }}
                      </Button>
                    </div>
                  </div>

                  <p
                    v-if="rulesError"
                    role="alert"
                    class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
                  >
                    {{ rulesError }}
                  </p>

                  <div
                    v-if="!draftRequiredFields.length"
                    class="rounded-lg border border-dashed border-outline-gray-2 bg-white p-4 text-center text-xs text-ink-gray-5"
                  >
                    {{ __('No dynamic required fields configured for this stage.') }}
                  </div>

                  <div v-else class="space-y-2.5">
                    <div
                      v-for="(reqRow, rIdx) in draftRequiredFields"
                      :key="reqRow._key"
                      class="grid grid-cols-1 gap-2 rounded-lg border border-outline-gray-2 bg-white p-3 sm:grid-cols-12 sm:items-center"
                    >
                      <div class="sm:col-span-4">
                        <select
                          v-model="reqRow.fieldname"
                          :disabled="!canManage"
                          class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-xs disabled:bg-surface-gray-1"
                        >
                          <option value="">{{ __('Select Deal Field') }}</option>
                          <option
                            v-for="opt in allowedDealFields"
                            :key="opt.fieldname"
                            :value="opt.fieldname"
                          >
                            {{ __(opt.label) }}
                          </option>
                        </select>
                      </div>

                      <div class="sm:col-span-5">
                        <input
                          v-model="reqRow.error_message"
                          type="text"
                          :disabled="!canManage"
                          :placeholder="__('Optional guidance message')"
                          class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-2.5 text-xs disabled:bg-surface-gray-1"
                        />
                      </div>

                      <div class="flex items-center justify-between gap-2 sm:col-span-3 sm:justify-end">
                        <label class="inline-flex cursor-pointer items-center gap-1.5 text-xs text-ink-gray-7">
                          <input
                            type="checkbox"
                            :checked="Boolean(reqRow.enabled)"
                            :disabled="!canManage"
                            class="rounded border-outline-gray-3"
                            @change="reqRow.enabled = $event.target.checked ? 1 : 0"
                          />
                          <span>{{ __('Enabled') }}</span>
                        </label>
                        <Button
                          v-if="canManage"
                          variant="ghost"
                          size="sm"
                          icon="trash-2"
                          :aria-label="__('Remove required field')"
                          @click="removeRequiredField(rIdx)"
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <!-- SUMMARY -->
                <label class="block space-y-1.5">
                  <span class="text-xs font-medium text-ink-gray-7">
                    {{ __('Playbook Guidance Summary') }}
                  </span>
                  <textarea
                    v-model="draftSummary"
                    rows="2"
                    :disabled="!canManage"
                    :placeholder="__('Explain what Sales should verify or achieve in this stage...')"
                    class="w-full resize-y rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm disabled:bg-surface-gray-1"
                  />
                </label>

                <!-- VALIDATION ERROR -->
                <p
                  v-if="formError"
                  role="alert"
                  class="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
                >
                  {{ formError }}
                </p>

                <!-- STEPS -->
                <div v-if="!draftSteps.length" class="rounded-lg border border-dashed border-outline-gray-2 p-6 text-center text-sm text-ink-gray-5">
                  {{ __('No steps configured for this stage yet.') }}
                </div>

                <div v-else class="space-y-3">
                  <div
                    v-for="(step, idx) in draftSteps"
                    :key="step._key"
                    class="space-y-3 rounded-xl border border-outline-gray-2 bg-gray-50/70 p-4"
                  >
                    <div class="flex flex-wrap items-center justify-between gap-2">
                      <span class="text-xs font-semibold text-ink-gray-7">
                        {{ __('Step') }} #{{ idx + 1 }}
                      </span>

                      <div v-if="canManage" class="flex items-center gap-1">
                        <Button
                          variant="ghost"
                          size="sm"
                          icon="arrow-up"
                          :disabled="idx === 0"
                          :aria-label="__('Move step up')"
                          @click="moveStep(idx, -1)"
                        />
                        <Button
                          variant="ghost"
                          size="sm"
                          icon="arrow-down"
                          :disabled="idx === draftSteps.length - 1"
                          :aria-label="__('Move step down')"
                          @click="moveStep(idx, 1)"
                        />
                        <Button
                          variant="ghost"
                          size="sm"
                          icon="trash-2"
                          :aria-label="__('Remove step')"
                          @click="removeStep(idx)"
                        />
                      </div>
                    </div>

                    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <label class="block space-y-1">
                        <span class="text-xs text-ink-gray-6">
                          {{ __('Step Title') }} *
                        </span>
                        <input
                          v-model="step.step_title"
                          type="text"
                          :disabled="!canManage"
                          :placeholder="__('e.g. Confirm budget & decision timeline')"
                          class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm disabled:bg-surface-gray-1"
                        />
                      </label>

                      <label class="block space-y-1">
                        <span class="text-xs text-ink-gray-6">
                          {{ __('Step Key') }}
                        </span>
                        <input
                          v-model="step.step_key"
                          type="text"
                          :disabled="!canManage"
                          :placeholder="__('Auto-generated if blank')"
                          class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm disabled:bg-surface-gray-1"
                        />
                      </label>
                    </div>

                    <label class="block space-y-1">
                      <span class="text-xs text-ink-gray-6">
                        {{ __('Instructions') }}
                      </span>
                      <textarea
                        v-model="step.step_description"
                        rows="2"
                        :disabled="!canManage"
                        class="w-full resize-y rounded-md border border-outline-gray-2 bg-white px-3 py-2 text-sm disabled:bg-surface-gray-1"
                      />
                    </label>

                    <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <label class="block space-y-1">
                        <span class="text-xs text-ink-gray-6">
                          {{ __('Default Priority') }}
                        </span>
                        <select
                          v-model="step.default_priority"
                          :disabled="!canManage"
                          class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
                        >
                          <option v-for="p in PLAYBOOK_PRIORITIES" :key="p" :value="p">
                            {{ __(p) }}
                          </option>
                        </select>
                      </label>

                      <label class="block space-y-1">
                        <span class="text-xs text-ink-gray-6">
                          {{ __('Due In Days') }}
                        </span>
                        <input
                          v-model="step.due_in_days"
                          type="number"
                          min="0"
                          max="365"
                          :disabled="!canManage"
                          class="h-9 w-full rounded-md border border-outline-gray-2 bg-white px-3 text-sm tabular-nums disabled:bg-surface-gray-1"
                        />
                      </label>

                      <label class="block space-y-1">
                        <span class="text-xs text-ink-gray-6">
                          {{ __('Assignee Rule') }}
                        </span>
                        <select
                          v-model="step.assignee_rule"
                          :disabled="!canManage"
                          class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm disabled:bg-surface-gray-1"
                        >
                          <option
                            v-for="rule in PLAYBOOK_ASSIGNEE_RULES"
                            :key="rule.value"
                            :value="rule.value"
                          >
                            {{ __(rule.label) }}
                          </option>
                        </select>
                      </label>
                    </div>

                    <div v-if="step.assignee_rule === 'Specific User'" class="space-y-1">
                      <span class="text-xs text-ink-gray-6">
                        {{ __('Specific User') }} *
                      </span>
                      <Link
                        :value="step.specific_user"
                        doctype="User"
                        size="control"
                        :disabled="!canManage"
                        :placeholder="__('Select User')"
                        @change="(val) => (step.specific_user = val || '')"
                      />
                    </div>

                    <div class="flex flex-wrap items-center gap-4 pt-1 text-xs text-ink-gray-8">
                      <label class="inline-flex cursor-pointer items-center gap-2">
                        <input
                          type="checkbox"
                          :checked="Boolean(step.auto_create_task)"
                          :disabled="!canManage"
                          class="rounded border-outline-gray-3"
                          @change="step.auto_create_task = $event.target.checked ? 1 : 0"
                        />
                        <span>{{ __('Auto-create Task on stage entry') }}</span>
                      </label>

                      <label class="inline-flex cursor-pointer items-center gap-2">
                        <input
                          type="checkbox"
                          :checked="Boolean(step.is_required)"
                          :disabled="!canManage"
                          class="rounded border-outline-gray-3"
                          @change="step.is_required = $event.target.checked ? 1 : 0"
                        />
                        <span>{{ __('Mark as Required') }}</span>
                      </label>

                      <label class="inline-flex cursor-pointer items-center gap-2">
                        <input
                          type="checkbox"
                          :checked="Boolean(step.enabled)"
                          :disabled="!canManage"
                          class="rounded border-outline-gray-3"
                          @change="step.enabled = $event.target.checked ? 1 : 0"
                        />
                        <span>{{ __('Enabled') }}</span>
                      </label>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- AUTOMATION EXECUTION LOGS (MANAGERS ONLY) -->
          <div
            v-if="canManage"
            class="rounded-xl border border-outline-gray-2 bg-white p-5"
          >
            <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 class="text-base font-semibold text-ink-gray-9">
                  {{ __('Auto-Task Execution Logs') }}
                </h2>
                <p class="text-xs text-ink-gray-5">
                  {{ __('Latest 30 stage automation executions and duplicate-prevention records.') }}
                </p>
              </div>
            </div>

            <div v-if="!logs.length" class="text-sm text-ink-gray-5">
              {{ __('No stage automation events recorded yet.') }}
            </div>

            <div v-else class="overflow-x-auto">
              <table class="min-w-full divide-y divide-outline-gray-1 text-left text-xs">
                <thead>
                  <tr class="text-ink-gray-5">
                    <th class="py-2 pr-3 font-medium">{{ __('Deal') }}</th>
                    <th class="py-2 pr-3 font-medium">{{ __('Stage') }}</th>
                    <th class="py-2 pr-3 font-medium">{{ __('Step') }}</th>
                    <th class="py-2 pr-3 font-medium">{{ __('Status') }}</th>
                    <th class="py-2 pr-3 font-medium">{{ __('Task') }}</th>
                    <th class="py-2 font-medium">{{ __('Triggered At') }}</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-outline-gray-1">
                  <tr v-for="log in logs" :key="log.name">
                    <td class="py-2 pr-3 font-medium text-ink-gray-9">
                      <button
                        type="button"
                        class="text-blue-700 hover:underline"
                        @click="router.push({ name: 'DealDetail', params: { dealId: log.deal } })"
                      >
                        {{ log.deal }}
                      </button>
                    </td>
                    <td class="py-2 pr-3 text-ink-gray-7">{{ log.to_stage }}</td>
                    <td class="py-2 pr-3 text-ink-gray-7">{{ log.step_title || log.step_key }}</td>
                    <td class="py-2 pr-3">
                      <span
                        class="inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium"
                        :class="logStatusBadgeClass(log.status)"
                      >
                        {{ __(log.status) }}
                      </span>
                    </td>
                    <td class="py-2 pr-3 font-mono text-[11px] text-ink-gray-7">
                      {{ log.task || '—' }}
                    </td>
                    <td class="py-2 tabular-nums text-ink-gray-6">
                      {{ String(log.triggered_at || '').slice(0, 19) }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- PIPELINE MODAL -->
    <div
      v-if="showPipelineModal"
      class="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div class="w-full max-w-md rounded-xl border border-outline-gray-2 bg-white shadow-xl" style="background-color: #ffffff;">
        <div class="border-b border-outline-gray-2 px-5 py-3.5">
          <h3 class="text-base font-semibold text-ink-gray-9">
            {{ pipelineForm.name ? __('Edit Pipeline') : __('New Pipeline') }}
          </h3>
        </div>
        <div class="space-y-3 px-5 py-4">
          <div v-if="pipelineModalError" role="alert" class="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {{ pipelineModalError }}
          </div>
          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-8">{{ __('Pipeline Name') }} *</span>
            <input v-model="pipelineForm.pipeline_name" type="text" maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm" />
          </label>
          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-8">{{ __('Description') }}</span>
            <textarea v-model="pipelineForm.description" rows="2" class="w-full rounded-md border border-outline-gray-2 px-3 py-2 text-sm" />
          </label>
          <div class="flex flex-wrap items-center gap-4 text-xs">
            <label class="inline-flex items-center gap-2">
              <input v-model="pipelineForm.is_default" type="checkbox" class="rounded border-outline-gray-3" />
              <span>{{ __('Set as Default Pipeline') }}</span>
            </label>
            <label class="inline-flex items-center gap-2">
              <input v-model="pipelineForm.enabled" type="checkbox" class="rounded border-outline-gray-3" />
              <span>{{ __('Enabled') }}</span>
            </label>
          </div>
        </div>
        <div class="flex items-center justify-between gap-2 border-t border-outline-gray-2 px-5 py-3">
          <Button variant="subtle" :disabled="savingPipeline" @click="showPipelineModal = false">{{ __('Cancel') }}</Button>
          <Button variant="solid" :loading="savingPipeline" @click="submitPipeline">{{ __('Save') }}</Button>
        </div>
      </div>
    </div>

    <!-- ADD STAGE MODAL -->
    <div
      v-if="showStageModal"
      class="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div class="w-full max-w-md rounded-xl border border-outline-gray-2 bg-white shadow-xl" style="background-color: #ffffff;">
        <div class="border-b border-outline-gray-2 px-5 py-3.5">
          <h3 class="text-base font-semibold text-ink-gray-9">{{ __('Add Stage') }}</h3>
        </div>
        <div class="space-y-3 px-5 py-4">
          <div v-if="stageModalError" role="alert" class="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {{ stageModalError }}
          </div>
          <label class="block space-y-1">
            <span class="text-xs font-medium text-ink-gray-8">{{ __('Stage Name') }} *</span>
            <input v-model="stageForm.stage_name" type="text" maxlength="140" class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm" />
          </label>
          <div class="grid grid-cols-2 gap-3">
            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-8">{{ __('Stage Type') }}</span>
              <select v-model="stageForm.stage_type" class="dt-filter-select h-9 w-full rounded-md border border-outline-gray-2 bg-white text-sm">
                <option value="OPEN">OPEN</option>
                <option value="WON">WON</option>
                <option value="LOST">LOST</option>
              </select>
            </label>
            <label class="block space-y-1">
              <span class="text-xs font-medium text-ink-gray-8">{{ __('Sort Order') }}</span>
              <input v-model.number="stageForm.sort_order" type="number" class="h-9 w-full rounded-md border border-outline-gray-2 px-3 text-sm tabular-nums" />
            </label>
          </div>
        </div>
        <div class="flex items-center justify-between gap-2 border-t border-outline-gray-2 px-5 py-3">
          <Button variant="subtle" :disabled="savingStage" @click="showStageModal = false">{{ __('Cancel') }}</Button>
          <Button variant="solid" :loading="savingStage" @click="submitStage">{{ __('Save') }}</Button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, call, toast } from 'frappe-ui'
import LayoutHeader from '@/components/LayoutHeader.vue'
import Link from '@/components/Controls/Link.vue'
import { filterStagesByPipeline, pickDefaultPipeline } from '@/utils/pipelines'
import { isRecordPermissionError, recordErrorText } from '@/utils/recordErrors'
import {
  PLAYBOOK_ASSIGNEE_RULES,
  PLAYBOOK_PRIORITIES,
  createEmptyPlaybookStep,
  logStatusBadgeClass,
  normalizePlaybookStepsForEdit,
  validatePlaybookSteps,
} from '@/utils/stagePlaybook'
import {
  normalizeRequiredFieldsForEdit,
  validateRequiredFieldsConfig,
} from '@/utils/stageRules'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const saving = ref(false)
const loadError = ref('')
const isPermissionError = ref(false)
const formError = ref('')
const canManage = ref(false)
const pipelines = ref([])
const selectedPipelineName = ref('')
const stages = ref([])
const logs = ref([])
const selectedStageName = ref('')
const draftSummary = ref('')
const draftSteps = ref([])
const allowedDealFields = ref([])
const stageRulesMap = ref({})
const draftRequiredFields = ref([])
const savingRules = ref(false)
const rulesError = ref('')

const showPipelineModal = ref(false)
const savingPipeline = ref(false)
const pipelineModalError = ref('')
const pipelineForm = reactive({ name: '', pipeline_name: '', description: '', is_default: false, enabled: true })

const showStageModal = ref(false)
const savingStage = ref(false)
const stageModalError = ref('')
const stageForm = reactive({ stage_name: '', stage_type: 'OPEN', sort_order: 10 })

const selectedPipelineObj = computed(() =>
  pipelines.value.find((p) => p.name === selectedPipelineName.value) || null
)

const filteredStages = computed(() =>
  selectedPipelineName.value
    ? filterStagesByPipeline(stages.value, selectedPipelineName.value, { includeDisabled: true })
    : stages.value
)

const selectedStage = computed(() =>
  filteredStages.value.find((s) => s.name === selectedStageName.value) || null
)

function syncDraftFromSelected() {
  formError.value = ''
  rulesError.value = ''
  if (!selectedStage.value) {
    draftSummary.value = ''
    draftSteps.value = []
    draftRequiredFields.value = []
    return
  }
  draftSummary.value = selectedStage.value.playbook_summary || ''
  draftSteps.value = normalizePlaybookStepsForEdit(selectedStage.value.steps)
  draftRequiredFields.value = normalizeRequiredFieldsForEdit(
    stageRulesMap.value[selectedStage.value.name] || [],
  )
}

function addRequiredField() {
  draftRequiredFields.value.push({
    _key: `req-${Date.now()}-${draftRequiredFields.value.length}`,
    fieldname: '',
    label: '',
    fieldtype: 'Data',
    options: null,
    error_message: '',
    enabled: 1,
  })
}

function removeRequiredField(index) {
  draftRequiredFields.value.splice(index, 1)
}

function selectStage(stageName) {
  selectedStageName.value = stageName
  syncDraftFromSelected()
}

function addStep() {
  draftSteps.value.push(createEmptyPlaybookStep(draftSteps.value.length + 1))
}

function removeStep(index) {
  draftSteps.value.splice(index, 1)
}

function moveStep(index, delta) {
  const target = index + delta
  if (target < 0 || target >= draftSteps.value.length) return
  const next = [...draftSteps.value]
  const [item] = next.splice(index, 1)
  next.splice(target, 0, item)
  draftSteps.value = next
}

function onPipelineSelect() {
  if (!filteredStages.value.some((s) => s.name === selectedStageName.value)) {
    selectedStageName.value = filteredStages.value[0]?.name || ''
  }
  syncDraftFromSelected()
}

function openPipelineModal(pl = null) {
  pipelineModalError.value = ''
  pipelineForm.name = pl?.name || ''
  pipelineForm.pipeline_name = pl?.pipeline_name || ''
  pipelineForm.description = pl?.description || ''
  pipelineForm.is_default = Boolean(pl?.is_default)
  pipelineForm.enabled = pl ? Boolean(pl.enabled) : true
  showPipelineModal.value = true
}

async function submitPipeline() {
  if (!pipelineForm.pipeline_name.trim()) {
    pipelineModalError.value = __('Pipeline Name is required.')
    return
  }
  savingPipeline.value = true
  pipelineModalError.value = ''
  try {
    const saved = await call('doublet_crm.api.pipelines.save_pipeline', {
      pipeline: pipelineForm.name || null,
      pipeline_name: pipelineForm.pipeline_name.trim(),
      description: pipelineForm.description.trim(),
      is_default: pipelineForm.is_default ? 1 : 0,
      enabled: pipelineForm.enabled ? 1 : 0,
      create_default_stages: pipelineForm.name ? 0 : 1,
    })
    showPipelineModal.value = false
    selectedPipelineName.value = saved?.name || selectedPipelineName.value
    toast.success(__('Pipeline saved'))
    await loadPlaybooks()
  } catch (e) {
    pipelineModalError.value = recordErrorText(e) || __('Unable to save Pipeline.')
  } finally {
    savingPipeline.value = false
  }
}

function openStageModal() {
  stageModalError.value = ''
  stageForm.stage_name = ''
  stageForm.stage_type = 'OPEN'
  stageForm.sort_order = (filteredStages.value.length + 1) * 10
  showStageModal.value = true
}

async function submitStage() {
  if (!stageForm.stage_name.trim()) {
    stageModalError.value = __('Stage Name is required.')
    return
  }
  savingStage.value = true
  stageModalError.value = ''
  try {
    const saved = await call('doublet_crm.api.pipelines.save_pipeline_stage', {
      pipeline: selectedPipelineName.value,
      stage_name: stageForm.stage_name.trim(),
      stage_type: stageForm.stage_type,
      sort_order: stageForm.sort_order,
    })
    showStageModal.value = false
    selectedStageName.value = saved?.name || selectedStageName.value
    toast.success(__('Stage saved'))
    await loadPlaybooks()
  } catch (e) {
    stageModalError.value = recordErrorText(e) || __('Unable to save Stage.')
  } finally {
    savingStage.value = false
  }
}

async function loadPlaybooks() {
  loading.value = true
  loadError.value = ''
  isPermissionError.value = false
  try {
    const [pRes, res, rulesRes] = await Promise.all([
      call('doublet_crm.api.pipelines.list_pipelines', { include_disabled: 1 }).catch(() => null),
      call('doublet_crm.api.stage_playbook.list_stage_playbooks'),
      call('doublet_crm.api.stage_rules.get_stage_required_fields'),
    ])
    canManage.value = Boolean(res?.can_manage)
    pipelines.value = Array.isArray(pRes?.pipelines) ? pRes.pipelines : []
    stages.value = Array.isArray(res?.stages) ? res.stages : []
    logs.value = Array.isArray(res?.logs) ? res.logs : []
    allowedDealFields.value = Array.isArray(rulesRes?.allowed_fields) ? rulesRes.allowed_fields : []
    const nextMap = {}
    for (const st of rulesRes?.stages || []) {
      nextMap[st.name] = st.required_fields || []
    }
    stageRulesMap.value = nextMap

    const requestedStage = String(route.query.stage || '').trim()
    if (requestedStage && stages.value.some((s) => s.name === requestedStage)) {
      const matched = stages.value.find((s) => s.name === requestedStage)
      if (matched?.pipeline) selectedPipelineName.value = matched.pipeline
      selectedStageName.value = requestedStage
    } else {
      if (!selectedPipelineName.value || !pipelines.value.some((p) => p.name === selectedPipelineName.value)) {
        selectedPipelineName.value = pickDefaultPipeline(pipelines.value, pRes?.default_pipeline)
      }
      if (!selectedStageName.value || !filteredStages.value.some((s) => s.name === selectedStageName.value)) {
        selectedStageName.value = filteredStages.value[0]?.name || ''
      }
    }
    syncDraftFromSelected()
  } catch (e) {
    isPermissionError.value = isRecordPermissionError(e)
    loadError.value = recordErrorText(e) || __('Unable to load Stage Playbooks.')
  } finally {
    loading.value = false
  }
}

async function saveSelectedRequiredFields() {
  if (!selectedStage.value || savingRules.value) return
  const check = validateRequiredFieldsConfig(draftRequiredFields.value, allowedDealFields.value, __)
  if (!check.valid) {
    rulesError.value = check.error
    return
  }

  rulesError.value = ''
  savingRules.value = true
  try {
    const rulesRes = await call('doublet_crm.api.stage_rules.save_stage_required_fields', {
      stage: selectedStage.value.name,
      required_fields: check.requiredFields,
    })
    allowedDealFields.value = Array.isArray(rulesRes?.allowed_fields) ? rulesRes.allowed_fields : []
    const nextMap = {}
    for (const st of rulesRes?.stages || []) {
      nextMap[st.name] = st.required_fields || []
    }
    stageRulesMap.value = nextMap
    syncDraftFromSelected()
    toast.success(__('Stage required fields saved'))
  } catch (e) {
    rulesError.value = recordErrorText(e) || __('Unable to save Stage required fields.')
    toast.error(rulesError.value)
  } finally {
    savingRules.value = false
  }
}

async function saveSelectedPlaybook() {
  if (!selectedStage.value || saving.value) return
  const check = validatePlaybookSteps(draftSteps.value, __)
  if (!check.valid) {
    formError.value = check.error
    return
  }

  formError.value = ''
  saving.value = true
  try {
    const res = await call('doublet_crm.api.stage_playbook.save_stage_playbook', {
      stage: selectedStage.value.name,
      playbook_summary: draftSummary.value,
      steps: check.steps,
    })
    canManage.value = Boolean(res?.can_manage)
    stages.value = Array.isArray(res?.stages) ? res.stages : []
    logs.value = Array.isArray(res?.logs) ? res.logs : []
    syncDraftFromSelected()
    toast.success(__('Stage playbook saved'))
  } catch (e) {
    formError.value = recordErrorText(e) || __('Unable to save Stage Playbook.')
    toast.error(formError.value)
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadPlaybooks()
})
</script>
