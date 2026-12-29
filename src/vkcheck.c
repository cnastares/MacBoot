// Prueba Vulkan sin superficie. Ejecuta y verifica un relleno en memoria
// coherente.
#include <stdio.h>
#include <string.h>
#include <vulkan/vulkan.h>
#define VK(call)                                                               \
  do {                                                                         \
    VkResult err = (call);                                                     \
    if (err != VK_SUCCESS) {                                                   \
      fprintf(stderr, "%s: %d\n", #call, err);                                 \
      return 1;                                                                \
    }                                                                          \
  } while (0)
int main(void) {
  VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
                           .apiVersion = VK_API_VERSION_1_3};
  VkInstanceCreateInfo ic = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
                             .pApplicationInfo = &app};
  VkInstance instance;
  VK(vkCreateInstance(&ic, NULL, &instance));
  uint32_t n = 16;
  VkPhysicalDevice gpus[16];
  VK(vkEnumeratePhysicalDevices(instance, &n, gpus));
  if (!n)
    return 1;
  for (uint32_t i = 0; i < n; i++) {
    VkPhysicalDevice gpu = gpus[i];
    VkPhysicalDeviceProperties p;
    vkGetPhysicalDeviceProperties(gpu, &p);
    printf("%s | Vulkan %u.%u.%u | ", p.deviceName,
           VK_VERSION_MAJOR(p.apiVersion), VK_VERSION_MINOR(p.apiVersion),
           VK_VERSION_PATCH(p.apiVersion));
    uint32_t count = 512;
    VkExtensionProperties ext[512];
    VK(vkEnumerateDeviceExtensionProperties(gpu, NULL, &count, ext));
    int fd = 0;
    for (uint32_t j = 0; j < count; j++)
      if (!strcmp(ext[j].extensionName, "VK_KHR_external_memory_fd"))
        fd = 1;
    printf("external_memory_fd=%d | ", fd);
    uint32_t qn = 64, q = 0;
    VkQueueFamilyProperties queues[64];
    vkGetPhysicalDeviceQueueFamilyProperties(gpu, &qn, queues);
    while (q < qn && !(queues[q].queueFlags & VK_QUEUE_GRAPHICS_BIT))
      q++;
    if (q == qn)
      return 2;
    float priority = 1;
    VkDeviceQueueCreateInfo qc = {
        .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex = q,
        .queueCount = 1,
        .pQueuePriorities = &priority};
    VkDeviceCreateInfo dc = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
                             .queueCreateInfoCount = 1,
                             .pQueueCreateInfos = &qc};
    VkDevice d;
    VK(vkCreateDevice(gpu, &dc, NULL, &d));
    VkQueue queue;
    vkGetDeviceQueue(d, q, 0, &queue);
    VkBufferCreateInfo bc = {.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
                             .size = 65536,
                             .usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT};
    VkBuffer b;
    VK(vkCreateBuffer(d, &bc, NULL, &b));
    VkMemoryRequirements req;
    vkGetBufferMemoryRequirements(d, b, &req);
    VkPhysicalDeviceMemoryProperties mem;
    vkGetPhysicalDeviceMemoryProperties(gpu, &mem);
    uint32_t t = 0, flags = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT |
                            VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    while (t < mem.memoryTypeCount &&
           (!(req.memoryTypeBits & (1u << t)) ||
            (mem.memoryTypes[t].propertyFlags & flags) != flags))
      t++;
    if (t == mem.memoryTypeCount)
      return 3;
    VkMemoryAllocateInfo ma = {.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
                               .allocationSize = req.size,
                               .memoryTypeIndex = t};
    VkDeviceMemory m;
    VK(vkAllocateMemory(d, &ma, NULL, &m));
    VK(vkBindBufferMemory(d, b, m, 0));
    VkCommandPoolCreateInfo pc = {
        .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
        .queueFamilyIndex = q};
    VkCommandPool pool;
    VK(vkCreateCommandPool(d, &pc, NULL, &pool));
    VkCommandBufferAllocateInfo ca = {
        .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool = pool,
        .commandBufferCount = 1};
    VkCommandBuffer cmd;
    VK(vkAllocateCommandBuffers(d, &ca, &cmd));
    VkCommandBufferBeginInfo begin = {
        .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    VK(vkBeginCommandBuffer(cmd, &begin));
    vkCmdFillBuffer(cmd, b, 0, 65536, 0x12345678);
    VkMemoryBarrier barrier = {.sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
                               .srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT,
                               .dstAccessMask = VK_ACCESS_HOST_READ_BIT};
    vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT,
                         VK_PIPELINE_STAGE_HOST_BIT, 0, 1, &barrier, 0, NULL, 0,
                         NULL);
    VK(vkEndCommandBuffer(cmd));
    VkSubmitInfo sub = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO,
                        .commandBufferCount = 1,
                        .pCommandBuffers = &cmd};
    VK(vkQueueSubmit(queue, 1, &sub, VK_NULL_HANDLE));
    VK(vkQueueWaitIdle(queue));
    void *ptr;
    VK(vkMapMemory(d, m, 0, 65536, 0, &ptr));
    for (int j = 0; j < 16384; j++)
      if (((uint32_t *)ptr)[j] != 0x12345678)
        return 4;
    puts("64 KiB OK");
    vkUnmapMemory(d, m);
    vkDestroyCommandPool(d, pool, NULL);
    vkDestroyBuffer(d, b, NULL);
    vkFreeMemory(d, m, NULL);
    vkDestroyDevice(d, NULL);
  }
  vkDestroyInstance(instance, NULL);
  return 0;
}
