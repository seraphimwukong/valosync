<script setup lang="ts">
  import { onLaunch } from '@dcloudio/uni-app'
  import { useTokenStore } from '@packages/stores'

  onLaunch(async () => {
    await useTokenStore().restore()
  })
</script>

<style>
  page {
    background-color: #f5f7fa;
    font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
  }
</style>
