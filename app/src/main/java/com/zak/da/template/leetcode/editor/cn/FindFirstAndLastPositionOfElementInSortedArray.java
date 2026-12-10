package com.zak.da.template.leetcode.editor.cn;

import java.util.Arrays;

// 34. 在排序数组中查找元素的第一个和最后一个位置
// LeetCode: https://leetcode-cn.com/problems/find-first-and-last-position-of-element-in-sorted-array/
// Related Topics 面试刷题提纲

public class FindFirstAndLastPositionOfElementInSortedArray {

    public static void main(String[] args) {
        Solution solution = new FindFirstAndLastPositionOfElementInSortedArray().new Solution();
        System.out.println(Arrays.toString(solution.searchRange(new int[]{5, 7, 7, 8, 8, 10}, 8))); // [3, 4]
        System.out.println(Arrays.toString(solution.searchRange(new int[]{5, 7, 7, 8, 8, 10}, 6))); // [-1, -1]
        System.out.println(Arrays.toString(solution.searchRange(new int[]{}, 0)));                   // [-1, -1]
        System.out.println(Arrays.toString(solution.searchRange(new int[]{8}, 8)));                  // [0, 0]
    }

//leetcode submit region begin(Prohibit modification and deletion)
class Solution {
    public int[] searchRange(int[] nums, int target) {
        if (nums == null || nums.length == 0) {
            return new int[]{-1, -1};
        }
        int left = findBound(nums, target, true);
        if (left == -1) {
            return new int[]{-1, -1};
        }
        int right = findBound(nums, target, false);
        return new int[]{left, right};
    }

    private int findBound(int[] nums, int target, boolean isFirst) {
        int l = 0;
        int r = nums.length - 1;
        int ans = -1;
        while (l <= r) {
            int m = l + (r - l) / 2;
            if (nums[m] < target) {
                l = m + 1;
            } else if (nums[m] > target) {
                r = m - 1;
            } else {
                ans = m;
                if (isFirst) {
                    r = m - 1; // 继续向左找第一个位置
                } else {
                    l = m + 1; // 继续向右找最后一个位置
                }
            }
        }
        return ans;
    }
}
//leetcode submit region end(Prohibit modification and deletion)

}
