<template>
  <div class="procurement-methods">
    <ListPageHeader title="采购方式管理" :total="tableData?.length" unit="种采购方式">
      <template #actions>
        <el-button type="primary" @click="handleAdd"><el-icon><Plus /></el-icon>新增采购方式</el-button>
      </template>
    </ListPageHeader>
    <el-card>
      <el-table :data="tableData ?? []" v-loading="loading" style="width: 100%">
        <el-table-column prop="name" label="采购方式名称" />
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        <el-table-column prop="sort_order" label="排序" width="80" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'">
              {{ row.status === 1 ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button type="primary" link @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" link @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入采购方式名称" maxlength="100" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus/es/components/index'
import { getProcurementMethods, createProcurementMethod, updateProcurementMethod, deleteProcurementMethod } from '@/api/procurementMethod'
import ListPageHeader from '@/components/ListPageHeader.vue'

const loading = ref(false)
const submitLoading = ref(false)
const tableData = ref(null)
const dialogVisible = ref(false)
const dialogTitle = ref('新增采购方式')
const formRef = ref()
const currentId = ref(null)

const form = reactive({
  name: '',
  code: '',
  description: '',
  sort_order: 0,
  status: 1
})

const rules = {
  name: [{ required: true, message: '请输入采购方式名称', trigger: 'blur' }]
}

const fetchData = async () => {
  loading.value = true
  try {
    const res = await getProcurementMethods()
    if (res.code === 200) tableData.value = res.data
  } finally {
    loading.value = false
  }
}

const handleAdd = () => {
  currentId.value = null
  dialogTitle.value = '新增采购方式'
  Object.assign(form, { name: '', code: '', description: '', sort_order: 0, status: 1 })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  currentId.value = row.id
  dialogTitle.value = '编辑采购方式'
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!await formRef.value.validate().catch(() => false)) return
  submitLoading.value = true
  try {
    if (currentId.value) {
      await updateProcurementMethod(currentId.value, form)
      ElMessage.success('更新成功')
    } else {
      await createProcurementMethod(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm('确定要删除该采购方式吗？', '提示', { type: 'warning' }).then(async () => {
    await deleteProcurementMethod(row.id)
    ElMessage.success('删除成功')
    fetchData()
  }).catch(() => {})
}

onMounted(() => {
  fetchData()
})
</script>
